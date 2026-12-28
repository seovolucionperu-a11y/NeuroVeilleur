from pathlib import Path
"""Connect OA discovery, download and extraction; no paywall circumvention."""
import requests
from .unpaywall import UnpaywallClient
from .fulltext import download_pdf, extract_pdf_text, FullTextError
from .ocr import extract_scanned_pdf, OcrUnavailable

class FullTextPipeline:
    def __init__(self, database, email="info@umanchay.com", unpaywall=None, directory=None):
        self.db = database
        self.unpaywall = unpaywall or UnpaywallClient(email=email)
        self.directory = directory

    def process_ocr(self, paper, *, languages="eng+fra+spa"):
        """Run local OCR on an already downloaded scan; never fetches a new PDF."""
        try:
            pdf_path = Path(paper["fulltext_path"]).with_suffix(".pdf")
            if not pdf_path.is_file():
                raise FullTextError("Le PDF original est introuvable pour cette publication.")
            result = extract_scanned_pdf(pdf_path, languages=languages)
            if len(result["text"].strip()) < 100:
                self.db.update_fulltext(paper["id"], status="ocr_low_text", path=paper["fulltext_path"],
                                        chars=result["character_count"], pages=result["page_count"],
                                        error="OCR exécuté, mais texte récupéré insuffisant.")
                return {"status": "ocr_low_text", **{k:v for k,v in result.items() if k != "text"}}
            text_path = Path(paper["fulltext_path"])
            text_path.write_text(result["text"], encoding="utf-8")
            self.db.update_fulltext(paper["id"], status="extracted_ocr", path=text_path,
                                    chars=result["character_count"], pages=result["page_count"])
            return {"status": "extracted_ocr", "path": str(text_path), **{k:v for k,v in result.items() if k != "text"}}
        except (FullTextError, OcrUnavailable) as exc:
            self.db.update_fulltext(paper["id"], status="ocr_error", error=str(exc))
            return {"status": "ocr_error", "reason": str(exc)}

    def process(self, paper):
        paper_id, doi = paper["id"], paper["doi"]
        try:
            location = self.unpaywall.find_pdf(doi)
            if not location:
                self.db.update_fulltext(paper_id, status="unavailable")
                return {"status": "unavailable", "reason": "Aucun PDF en accès ouvert trouvé."}
            path = download_pdf(location["pdf_url"], doi, directory=self.directory)
            extracted = extract_pdf_text(path)
            text_path = path.with_suffix(".txt")
            text_path.write_text(extracted["text"], encoding="utf-8")
            if extracted["needs_ocr"]:
                self.db.update_fulltext(paper_id, status="ocr_required", path=text_path,
                                        chars=extracted["character_count"], pages=extracted["page_count"])
                return {"status": "ocr_required", "path": str(text_path), **{k:v for k,v in extracted.items() if k != "text"}}
            self.db.update_fulltext(paper_id, status="extracted", path=text_path,
                                    chars=extracted["character_count"], pages=extracted["page_count"])
            return {"status": "extracted", "path": str(text_path), **extracted}
        except (FullTextError, requests.RequestException) as exc:
            self.db.update_fulltext(paper_id, status="retry", error=str(exc))
            return {"status": "error", "reason": str(exc)}
