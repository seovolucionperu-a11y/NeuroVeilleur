from pathlib import Path
import pytest
from neuroveilleur.fulltext import download_pdf, extract_pdf_text, FullTextError
from neuroveilleur.unpaywall import UnpaywallClient
from neuroveilleur.database import Database

class Response:
    status_code = 200
    headers = {"Content-Type": "application/pdf"}
    def __init__(self, body=b"%PDF-1.4\nnot-a-real-pdf"):
        self.body = body
    def raise_for_status(self): pass
    def iter_content(self, chunk_size): yield self.body
    def json(self):
        return {"oa_status":"gold","oa_locations":[{"is_best":True,"url_for_pdf":"https://example.org/a.pdf","url":"https://example.org"}]}
    def __enter__(self): return self
    def __exit__(self, *args): pass

class Session:
    def __init__(self, response=None): self.response = response or Response()
    def get(self, *args, **kwargs): return self.response


def test_unpaywall_prefers_pdf_url():
    found = UnpaywallClient(session=Session()).find_pdf("10.1234/example")
    assert found["pdf_url"] == "https://example.org/a.pdf"
    assert found["oa_status"] == "gold"


def test_download_rejects_non_pdf(tmp_path):
    with pytest.raises(FullTextError, match="PDF valide"):
        download_pdf("https://example.org/file", "10.1234/x", tmp_path,
                     session=Session(Response(b"<html>not pdf</html>")))


def test_database_upgrades_fulltext_columns(tmp_path):
    db = Database(tmp_path / "test.sqlite")
    with db.connect() as con:
        assert "fulltext_status" in {r[1] for r in con.execute("PRAGMA table_info(papers)")}


def test_extract_pdf_reports_scanned_document(tmp_path):
    import fitz
    path = tmp_path / "scan.pdf"
    doc = fitz.open()
    doc.new_page()
    doc.save(path)
    doc.close()
    result = extract_pdf_text(path)
    assert result["needs_ocr"] is True
    assert result["page_count"] == 1


def test_openalex_doi_is_normalized():
    from neuroveilleur.openalex import OpenAlexClient
    paper = OpenAlexClient().normalize({"doi":"https://doi.org/10.1000/xyz", "title":"Test"})
    assert paper["doi"] == "10.1000/xyz"
    assert paper["landing_page"] == "https://doi.org/10.1000/xyz"


def test_ocr_unavailable_is_explicit_when_tesseract_missing(tmp_path, monkeypatch):
    from neuroveilleur import ocr
    monkeypatch.setattr(ocr.shutil, "which", lambda _name: None)
    with pytest.raises(ocr.OcrUnavailable, match="Tesseract"):
        ocr.extract_scanned_pdf(tmp_path / "scan.pdf")


def test_ocr_prefers_bundled_tesseract_in_frozen_app(tmp_path, monkeypatch):
    import sys
    from neuroveilleur import ocr
    app_dir = tmp_path / "NeuroVeilleur"
    bundled = app_dir / "tesseract" / "tesseract.exe"
    bundled.parent.mkdir(parents=True)
    bundled.write_bytes(b"test executable placeholder")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(app_dir / "NeuroVeilleur.exe"))
    monkeypatch.setattr(ocr.shutil, "which", lambda _name: None)
    assert ocr._find_tesseract() == bundled
