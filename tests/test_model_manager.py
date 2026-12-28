from pathlib import Path
import shutil

import pytest

from neuroveilleur.model_manager import ModelManager, ModelDownloadError, recommended_runtime


class FakeResponse:
    status_code = 200
    headers = {"Content-Length": "12"}
    def __init__(self, chunks): self.chunks = chunks
    def raise_for_status(self): pass
    def iter_content(self, chunk_size): yield from self.chunks
    def __enter__(self): return self
    def __exit__(self, *args): pass


class FakeSession:
    def __init__(self, response): self.response = response; self.calls = []
    def get(self, *args, **kwargs): self.calls.append((args, kwargs)); return self.response


def test_download_checks_gguf_and_saves_metadata(tmp_path):
    # Header + eight payload bytes. The Content-Length is intentionally exact.
    payload = b"GGUF" + b"12345678"
    response = FakeResponse([payload])
    response.headers = {"Content-Length": str(len(payload))}
    manager = ModelManager(tmp_path, url="https://example.org/model.gguf", session=FakeSession(response), expected_sha256=None)
    path = manager.download(min_free_gb=0)
    assert path.read_bytes() == payload
    assert manager.is_installed()
    assert manager.verify()["sha256"]
    assert manager.metadata.exists()


def test_rejects_non_https_url(tmp_path):
    with pytest.raises(ValueError):
        ModelManager(tmp_path, url="http://example.org/model.gguf")


def test_rejects_invalid_gguf_and_removes_partial(tmp_path):
    payload = b"not-a-model"
    response = FakeResponse([payload])
    response.headers = {"Content-Length": str(len(payload))}
    manager = ModelManager(tmp_path, url="https://example.org/model.gguf", session=FakeSession(response), expected_sha256=None)
    with pytest.raises(ModelDownloadError, match="GGUF"):
        manager.download(min_free_gb=0)
    assert not manager.partial.exists()


def test_runtime_profile_is_conservative_for_6gb_gpu():
    profile = recommended_runtime(6, 32)
    assert profile.n_gpu_layers == 8
    assert profile.n_ctx == 4096
    assert profile.n_threads >= 2


def test_checksum_mismatch_rejects_model(tmp_path):
    payload = b"GGUF" + b"12345678"
    response = FakeResponse([payload])
    response.headers = {"Content-Length": str(len(payload))}
    manager = ModelManager(tmp_path, url="https://example.org/model.gguf",
                           session=FakeSession(response), expected_sha256="0" * 64)
    with pytest.raises(ModelDownloadError, match="SHA-256"):
        manager.download(min_free_gb=0)
    assert not manager.destination.exists()


def test_download_resumes_partial_when_server_returns_206(tmp_path):
    payload = b"GGUF" + b"12345678"
    manager = ModelManager(tmp_path, url="https://example.org/model.gguf",
                           session=FakeSession(None), expected_sha256=None)
    manager.directory.mkdir(parents=True, exist_ok=True)
    manager.partial.write_bytes(payload[:5])
    response = FakeResponse([payload[5:]])
    response.status_code = 206
    response.headers = {"Content-Range": f"bytes 5-{len(payload)-1}/{len(payload)}", "Content-Length": str(len(payload)-5)}
    manager.session = FakeSession(response)
    assert manager.download(min_free_gb=0).read_bytes() == payload
    assert manager.session.calls[0][1]["headers"]["Range"] == "bytes=5-"
