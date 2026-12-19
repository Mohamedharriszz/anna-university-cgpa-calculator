from io import BytesIO
from pathlib import Path
from pypdf import PdfReader
from app.services.ocr import OCREngineUnavailable,PaddleOCRAdapter,TesseractAdapter,preprocess_image,tokens_to_text,validate_image
from app.services.result_parser import parse_result_text
MAX_UPLOAD_BYTES=12*1024*1024
MAX_PDF_PAGES=30
def _ocr_tokens(image):
    processed=preprocess_image(image)
    try: return PaddleOCRAdapter().extract(processed)
    except OCREngineUnavailable as paddle_error:
        try: return TesseractAdapter().extract(processed)
        except OCREngineUnavailable as tess_error:
            raise RuntimeError(f"No OCR engine is available. PaddleOCR: {paddle_error}. Tesseract: {tess_error}") from tess_error
def _ocr_pdf_page(page):
    import fitz
    from PIL import Image
    pix=page.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False)
    image=Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
    tokens=_ocr_tokens(image)
    return tokens_to_text(tokens),tokens
def extract_document(filename:str,data:bytes)->dict:
    if not data or len(data)>MAX_UPLOAD_BYTES: raise ValueError("File is empty or exceeds the 12 MB upload limit")
    suffix=Path(filename or "").suffix.lower()
    if suffix==".pdf":
        try:
            reader=PdfReader(BytesIO(data),strict=False)
            if len(reader.pages)>MAX_PDF_PAGES: raise ValueError(f"PDF exceeds the {MAX_PDF_PAGES}-page limit")
            page_texts=[]; token_pages=[]
            needs_ocr=[i for i,p in enumerate(reader.pages) if len((p.extract_text() or "").strip())<20]
            pdf_doc=None
            if needs_ocr:
                try:
                    import fitz
                    pdf_doc=fitz.open(stream=data,filetype="pdf")
                except ImportError: pdf_doc=None
            for index,page in enumerate(reader.pages):
                text=page.extract_text() or ""
                if index in needs_ocr and pdf_doc is not None:
                    ocr_text,tokens=_ocr_pdf_page(pdf_doc[index])
                    if ocr_text.strip():
                        text=ocr_text
                        token_pages.append({"page":index+1,"tokens":[{"text":t.text,"confidence":t.confidence,"box":t.box,"engine":t.engine} for t in tokens]})
                page_texts.append(text)
            if pdf_doc is not None: pdf_doc.close()
        except ValueError: raise
        except RuntimeError: raise
        except Exception as exc: raise ValueError("Unreadable or corrupt PDF") from exc
        raw_text="\n".join(page_texts)
        return {"filename":filename,"document_type":"pdf","page_count":len(reader.pages),"raw_text":raw_text,**parse_result_text(raw_text),"ocr_pages":token_pages,"message":"Extracted text and OCR fields are candidates only. Verify all fields against the original result."}
    if suffix in {".png",".jpg",".jpeg",".webp",".bmp"}:
        tokens=_ocr_tokens(validate_image(data)); raw_text=tokens_to_text(tokens)
        return {"filename":filename,"document_type":"image","page_count":1,"raw_text":raw_text,**parse_result_text(raw_text),"tokens":[{"text":t.text,"confidence":t.confidence,"box":t.box,"engine":t.engine} for t in tokens],"message":"OCR tokens and parsed fields are unverified candidates. Confirm course codes, grades and semester manually."}
    raise ValueError("Only PDF, PNG, JPG, JPEG, WEBP and BMP files are supported")
