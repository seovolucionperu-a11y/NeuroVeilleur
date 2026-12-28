"""Safe, resumable first-run download and local GGUF model management."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import threading
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable
from urllib.parse import urlparse

import requests

MODEL_ID = "qwen2.5-7b-instruct-q4_k_m"
MODEL_FILENAME = "Qwen2.5-7B-Instruct-Q4_K_M.gguf"
MODEL_URL = (
    "https://huggingface.co/bartowski/Qwen2.5-7B-Instruct-GGUF/resolve/main/"
    "Qwen2.5-7B-Instruct-Q4_K_M.gguf"
)
MIN_FREE_GB = 8.0
EXPECTED_SHA256 = "da5c9930891bea8fef464ab3827008e1c461000d9911be8da474e0c6772f4689"
CHUNK_SIZE = 1024 * 1024


@dataclass(frozen=True)
class RuntimeProfile:
    n_threads: int
    n_gpu_layers: int
    n_ctx: int
    explanation: str


def recommended_runtime(vram_gb: float | None = None, ram_gb: float | None = None) -> RuntimeProfile:
    """Conservative profile; users can adjust after a real hardware test."""
    if vram_gb is None:
        vram_gb = 6.0
    if ram_gb is None:
        ram_gb = 32.0
    threads = max(2, min(8, (os.cpu_count() or 6) - 2))
    if vram_gb >= 10:
        layers, ctx = 24, 8192
    elif vram_gb >= 8:
        layers, ctx = 18, 4096
    elif vram_gb >= 5:
        layers, ctx = 8, 4096
    else:
        layers, ctx = 0, 2048
    if ram_gb < 16:
        ctx = min(ctx, 2048)
        layers = min(layers, 4)
    return RuntimeProfile(threads, layers, ctx,
        f"Réglage prudent estimé pour {vram_gb:g} Go de VRAM et {ram_gb:g} Go de RAM. "
        "Le nombre de couches GPU devra être confirmé sur la machine réelle.")


class ModelDownloadError(RuntimeError):
    pass


class ModelManager:
    def __init__(self, directory: Path, *, url: str = MODEL_URL,
                 filename: str = MODEL_FILENAME, session: requests.Session | None = None,
                 expected_sha256: str | None = EXPECTED_SHA256):
        self.directory = Path(directory)
        self.url, self.filename = url, filename
        self.expected_sha256 = expected_sha256
        self.session = session or requests.Session()
        self.destination = self.directory / filename
        self.partial = self.directory / (filename + ".part")
        self.metadata = self.directory / (filename + ".json")
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("Le téléchargement du modèle doit utiliser une URL HTTPS.")

    def is_installed(self) -> bool:
        return self.destination.is_file() and self._valid_gguf(self.destination)

    @staticmethod
    def _valid_gguf(path: Path) -> bool:
        try:
            with path.open("rb") as stream:
                return stream.read(4) == b"GGUF"
        except OSError:
            return False

    def status(self) -> dict:
        size = self.destination.stat().st_size if self.destination.exists() else 0
        partial = self.partial.stat().st_size if self.partial.exists() else 0
        return {"installed": self.is_installed(), "path": str(self.destination),
                "size_bytes": size, "partial_bytes": partial}

    def download(self, progress: Callable[[int, int | None], None] | None = None,
                 *, min_free_gb: float = MIN_FREE_GB) -> Path:
        self.directory.mkdir(parents=True, exist_ok=True)
        if self.is_installed():
            return self.destination
        if self.destination.exists():
            self.destination.unlink()
        free = shutil.disk_usage(self.directory).free
        if free < min_free_gb * 1024**3:
            raise ModelDownloadError(
                f"Espace disque insuffisant : {free / 1024**3:.1f} Go libres, "
                f"{min_free_gb:.1f} Go requis au minimum."
            )

        offset = self.partial.stat().st_size if self.partial.exists() else 0
        headers = {"User-Agent": "NeuroVeilleur/0.5.0 model-manager"}
        if offset:
            headers["Range"] = f"bytes={offset}-"
        try:
            response = self.session.get(self.url, headers=headers, stream=True,
                                        timeout=(20, 90), allow_redirects=True)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise ModelDownloadError(f"Connexion au dépôt du modèle impossible : {exc}") from exc

        # If the server ignored Range, restart instead of corrupting the partial file.
        append = offset > 0 and response.status_code == 206
        if offset and not append:
            offset = 0
        content_range = response.headers.get("Content-Range", "")
        total = None
        if append and "/" in content_range:
            try:
                total = int(content_range.rsplit("/", 1)[1])
            except ValueError:
                total = None
        if total is None:
            length = response.headers.get("Content-Length")
            if length and length.isdigit():
                total = int(length) + (offset if append else 0)
        mode = "ab" if append else "wb"
        written = offset
        try:
            with response, self.partial.open(mode) as output:
                for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                    if not chunk:
                        continue
                    output.write(chunk)
                    written += len(chunk)
                    if progress:
                        progress(written, total)
                output.flush()
                os.fsync(output.fileno())
        except (OSError, requests.RequestException) as exc:
            raise ModelDownloadError(
                f"Téléchargement interrompu. Il pourra reprendre au prochain lancement : {exc}"
            ) from exc

        if total is not None and written != total:
            raise ModelDownloadError(
                f"Téléchargement incomplet ({written} octets reçus sur {total}). "
                "Relancez le téléchargement pour reprendre."
            )
        if not self._valid_gguf(self.partial):
            self.partial.unlink(missing_ok=True)
            raise ModelDownloadError("Le fichier reçu n'est pas un modèle GGUF valide.")
        self.partial.replace(self.destination)
        digest = self._sha256(self.destination)
        if self.expected_sha256 and digest.lower() != self.expected_sha256.lower():
            self.destination.unlink(missing_ok=True)
            raise ModelDownloadError("La somme SHA-256 ne correspond pas au modèle officiel attendu.")
        metadata = {"model_id": MODEL_ID, "filename": self.filename, "source": self.url,
                    "size_bytes": self.destination.stat().st_size, "sha256": digest,
                    "verified": "GGUF header + SHA-256"}
        self.metadata.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        return self.destination

    @staticmethod
    def _sha256(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(CHUNK_SIZE), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def verify(self) -> dict:
        if not self.is_installed():
            raise ModelDownloadError("Aucun modèle GGUF valide n'est installé.")
        return {"path": str(self.destination), "size_bytes": self.destination.stat().st_size,
                "sha256": self._sha256(self.destination)}
