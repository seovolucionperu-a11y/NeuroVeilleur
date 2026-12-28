"""Safe-ish open-access PDF download and text extraction utilities."""
from __future__ import annotations
from pathlib import Path
import hashlib
import re
import requests
import fitz
from .config import APP_DIR

PDF_DIR = APP_DIR / "pdf"
MAX_PDF_BYTES = 80 * 1024 * 1024

class FullTextError(RuntimeError):
    pass

def _safe_name(doi: str) -> str:
    digest = hashlib.sha256(doi.encode("utf-8")).hexdigest()[:20]
    return digest + ".pdf"

def download_pdf(url: str, doi: str, directory: Path | None = None, session=None, timeout: int = 45) -> Path:
    if not url or not url.startswith("https://"):
        raise FullTextError("URL PDF absente ou non sécurisée (HTTPS requis).")
    target_dir = directory or PDF_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / _safe_name(doi)
    client = session or requests.Session()
    try:
        with client.get(url, stream=True, timeout=timeout, headers={"User-Agent": "NeuroVeilleur/0.3 (scientific-literature-monitor)"}) as response:
            response.raise_for_status()
            content_type = response.headers.get("Content-Type", "").lower()
            chunks, size = [], 0
            for chunk in response.iter_content(1024 * 128):
                if not chunk:
                    continue
                size += len(chunk)
                if size > MAX_PDF_BYTES:
                    raise FullTextError("PDF trop volumineux (limite 80 Mo).")
                chunks.append(chunk)
        payload = b"".join(chunks)
        if not payload.startswith(b"%PDF-"):
            raise FullTextError(f"Le serveur n'a pas renvoyé un PDF valide (type: {content_type or 'inconnu'}).")
        target.write_bytes(payload)
        return target
    except requests.RequestException as exc:
        raise FullTextError(f"Échec du téléchargement : {exc}") from exc

def extract_pdf_text(path: Path, max_pages: int | None = None) -> dict:
    try:
        doc = fitz.open(path)
        page_count = len(doc)
        pages = doc[:max_pages] if max_pages else doc
        extracted_pages = len(pages)
        text = "\n\n".join(page.get_text("text") for page in pages)
        doc.close()
    except Exception as exc:
        raise FullTextError(f"Impossible de lire le PDF : {exc}") from exc
    cleaned = re.sub(r"[\t\u00a0 ]+", " ", text)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return {"text": cleaned, "page_count": page_count, "extracted_pages": extracted_pages,
            "needs_ocr": len(cleaned) < 300, "character_count": len(cleaned)}
