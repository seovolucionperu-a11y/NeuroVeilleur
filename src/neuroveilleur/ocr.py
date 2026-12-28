"""Optional local OCR for scanned PDFs using bundled or system Tesseract."""
from __future__ import annotations
from pathlib import Path
import os
import shutil
import sys
import fitz


class OcrUnavailable(RuntimeError):
    pass


def _find_tesseract() -> Path | None:
    """Prefer the copy shipped beside the packaged application, then PATH."""
    candidates: list[Path] = []
    if getattr(sys, "frozen", False):
        # In the installed onedir layout: NeuroVeilleur/tesseract/tesseract.exe
        candidates.append(Path(sys.executable).resolve().parent / "tesseract" / "tesseract.exe")
        # Also support PyInstaller's temporary extraction directory.
        candidates.append(Path(getattr(sys, "_MEIPASS", "")) / "tesseract" / "tesseract.exe")
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    located = shutil.which("tesseract")
    return Path(located) if located else None


def extract_scanned_pdf(path: Path, *, languages: str = "eng+fra+spa", dpi: int = 180) -> dict:
    """OCR pages locally; uses bundled Tesseract when installed with NeuroVeilleur."""
    executable = _find_tesseract()
    if not executable:
        raise OcrUnavailable("Tesseract OCR est introuvable. Réinstallez NeuroVeilleur ou installez Tesseract.")
    try:
        import pytesseract
        from PIL import Image
    except ImportError as exc:
        raise OcrUnavailable("Les composants Python de l'OCR sont absents. Réinstallez NeuroVeilleur.") from exc
    pytesseract.pytesseract.tesseract_cmd = str(executable)
    tessdata = executable.parent / "tessdata"
    if tessdata.is_dir():
        os.environ["TESSDATA_PREFIX"] = str(tessdata)
    doc = fitz.open(path)
    pages = []
    try:
        for page in doc:
            pix = page.get_pixmap(dpi=dpi, alpha=False)
            image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            try:
                pages.append(pytesseract.image_to_string(image, lang=languages, config="--psm 3"))
            except pytesseract.TesseractError as exc:
                raise OcrUnavailable(f"Langues OCR indisponibles ({languages}) ou erreur Tesseract : {exc}") from exc
    finally:
        doc.close()
    text = "\n\n".join(p.strip() for p in pages if p.strip())
    return {"text": text, "page_count": len(pages), "character_count": len(text), "languages": languages}
