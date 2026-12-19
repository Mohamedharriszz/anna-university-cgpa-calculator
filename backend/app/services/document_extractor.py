from io import BytesIO
from pathlib import Path
from pypdf import PdfReader
from app.services.ocr import validate_image, preprocess_image, TesseractAdapter, OCREngineUnavailable
from app.services.result_parser import parse_result_text
MAX_UPLOAD_BYTES = 12 * 1024 * 1024
MAX_PDF_PAGES = 30
def extract_document(filename: str, data: bytes) -> dict:
    if not data or len(data) > MAX_UPLOAD_BYTES:
        raise ValueError("File is empty or exceeds the 12 MB upload limit")
    suffix = Path(filename or "").suffix.lower()
    if suffix == ".pdf":
        try:
            reader = PdfReader(BytesIO(data), strict=False)
            if len(reader.pages) > MAX_PDF_PAGES:
                raise ValueError(f"PDF exceeds the {MAX_PDF_PAGES}-page limit")
            raw_text = "\n".join(page.extract_text() or "" for page in reader.pages)
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError("Unreadable or corrupt PDF") from exc
        return {"filename": filename, "document_type": "pdf", "page_count": len(reader.pages),
                "raw_text": raw_text, **parse_result_text(raw_text),
                "message": "PDF text is extracted. Parsed fields are candidates and require manual review; scanned PDFs need OCR."}
    if suffix in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}:
        image = preprocess_image(validate_image(data))
        try:
            tokens = TesseractAdapter().extract(image)
        except OCREngineUnavailable as exc:
            raise RuntimeError(str(exc)) from exc
        raw_text = " ".join(token.text for token in tokens)
        return {"filename": filename, "document_type": "image", "page_count": 1,
                "raw_text": raw_text, **parse_result_text(raw_text),
                "tokens": [{"text": t.text, "confidence": t.confidence, "engine": t.engine} for t in tokens],
                "message": "OCR tokens and parsed fields are unverified candidates. Confirm course codes, grades and semester manually."}
    raise ValueError("Only PDF, PNG, JPG, JPEG, WEBP and BMP files are supported")
