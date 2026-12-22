from io import BytesIO
from pathlib import Path
import logging
import math
from pypdf import PdfReader
from app.services.ocr import preprocess_image,tokens_to_text,validate_image,confidence_for_token
from app.services.ocr_runtime import extract_tokens,extract_pdf_text
logger=logging.getLogger(__name__)
from app.services.calibration import calibrate_confidence
from app.services.result_parser import parse_result_text
MAX_UPLOAD_BYTES=12*1024*1024
MAX_PDF_PAGES=30
MAX_PDF_RENDER_PIXELS=9_000_000
MAX_PDF_PAGE_DIMENSION=10_000


def page_requires_ocr(native_text: str) -> bool:
    """Use OCR when a PDF page has little text or no parseable course row.

    Some scanned PDFs contain an invisible OCR/text layer that is long enough
    to look non-empty but is unusable for result extraction. Candidate-aware
    fallback catches those pages without needlessly rasterizing clean pages.
    """
    text = (native_text or "").strip()
    parsed = parse_result_text(text)
    # A row containing only a likely OCR-confused course code is not a clean
    # native-text match; let OCR produce an independent review candidate.
    return len(text) < 20 or not any(
        candidate.get("course_code_status") == "pattern_match"
        for candidate in parsed.get("course_candidates", [])
    )
def pdf_render_scale(width:float,height:float)->float:
    if width<=0 or height<=0 or max(width,height)>MAX_PDF_PAGE_DIMENSION:
        raise ValueError("PDF page dimensions exceed supported bounds")
    dimension_scale=min(2.0,3000.0/max(width,height))
    pixel_budget_scale=math.sqrt(MAX_PDF_RENDER_PIXELS/(width*height))
    return min(dimension_scale,pixel_budget_scale)
def _ocr_tokens(image):
    # Preprocess once, then use Gemini (when configured) or cached local OCR.
    processed=preprocess_image(image)
    return extract_tokens(processed)
def _ocr_pdf_page(page):
    import fitz
    from PIL import Image
    scale=pdf_render_scale(float(page.rect.width),float(page.rect.height))
    pix=page.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False)
    if pix.width*pix.height>MAX_PDF_RENDER_PIXELS: raise ValueError("PDF page raster exceeds the 9-megapixel safety limit")
    image=Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
    tokens=_ocr_tokens(image)
    return tokens_to_text(tokens),tokens
def _annotate_candidates(parsed:dict,tokens:list):
    for candidate in parsed.get("course_candidates",[]):
        code_conf=confidence_for_token(tokens,candidate["course_code_candidate"])
        grade=candidate.get("grade_candidate")
        grade_conf=confidence_for_token(tokens,grade) if grade else 0.0
        code_decision=calibrate_confidence(code_conf,field_type="course_code")
        grade_decision=calibrate_confidence(grade_conf,field_type="grade")
        semester=candidate.get("semester_candidate")
        roman={1:"I",2:"II",3:"III",4:"IV",5:"V",6:"VI",7:"VII",8:"VIII"}
        semester_token=roman.get(semester,str(semester)) if semester is not None else ""
        semester_conf=confidence_for_token(tokens,semester_token) if semester_token else 0.0
        semester_decision=calibrate_confidence(semester_conf,field_type="semester")
        candidate["ocr_calibration"]={
            "course_code":{"confidence":code_conf,"decision":code_decision.decision,"threshold":code_decision.threshold,"method":code_decision.method,"reasons":list(code_decision.reasons)},
            "grade":{"confidence":grade_conf,"decision":grade_decision.decision,"threshold":grade_decision.threshold,"method":grade_decision.method,"reasons":list(grade_decision.reasons)},"semester":{"confidence":semester_conf,"decision":semester_decision.decision,"threshold":semester_decision.threshold,"method":semester_decision.method,"reasons":list(semester_decision.reasons)}
        }
        candidate["requires_manual_review"]=True
    return parsed
def _annotate_pdf_candidates_by_page(parsed:dict,page_texts:list[str],tokens_by_page:dict[int,list])->dict:
    """Attach OCR confidence only from the page that produced each candidate."""
    page_ranges=[]
    first_line=1
    for page_number,page_text in enumerate(page_texts,start=1):
        line_count=sum(1 for line in page_text.splitlines() if line.strip())
        last_line=first_line+line_count-1
        page_ranges.append((first_line,last_line,page_number))
        first_line=last_line+1
    for candidate in parsed.get("course_candidates",[]):
        line_number=candidate.get("source_line_number")
        if not isinstance(line_number,int):
            continue
        page_number=next((number for start,end,number in page_ranges if start<=line_number<=end),None)
        page_tokens=tokens_by_page.get(page_number,[]) if page_number is not None else []
        if page_tokens:
            _annotate_candidates({"course_candidates":[candidate]},page_tokens)
    return parsed

def extract_document(filename:str,data:bytes)->dict:
    if not data or len(data)>MAX_UPLOAD_BYTES: raise ValueError("File is empty or exceeds the 12 MB upload limit")
    suffix=Path(filename or "").suffix.lower()
    if suffix==".pdf":
        pdf_doc=None
        reader=None
        try:
            reader=PdfReader(BytesIO(data),strict=False)
            if reader.is_encrypted:
                raise ValueError("Password-protected PDFs are not supported")
            if len(reader.pages)>MAX_PDF_PAGES:
                raise ValueError(f"PDF exceeds the {MAX_PDF_PAGES}-page limit")
            page_texts=[]; token_pages=[]; tokens_by_page={}
            # Extract the embedded text layer exactly once per page; the prior
            # flow parsed every page again during the OCR pass.
            native_texts=[page.extract_text() or "" for page in reader.pages]
            needs_ocr=[i for i,text in enumerate(native_texts) if page_requires_ocr(text)]
            # One Gemini request can transcribe all pages of a scanned/mixed PDF.
            # If unavailable or over quota, continue with the bounded local page OCR.
            if needs_ocr:
                gemini_text=extract_pdf_text(data)
                if gemini_text:
                    parsed=parse_result_text(gemini_text)
                    return {"filename":filename,"document_type":"pdf","page_count":len(reader.pages),"raw_text":gemini_text,**parsed,"ocr_pages":[],"ocr_provider":"gemini","message":"Gemini transcribed the PDF. Extracted fields are candidates only; verify every field against the original result."}
            if needs_ocr:
                try:
                    import fitz
                    pdf_doc=fitz.open(stream=data,filetype="pdf")
                except ImportError:
                    pdf_doc=None
            for index,page in enumerate(reader.pages):
                text=native_texts[index]
                if index in needs_ocr and pdf_doc is not None:
                    ocr_text,tokens=_ocr_pdf_page(pdf_doc[index])
                    if ocr_text.strip():
                        text=ocr_text; tokens_by_page[index+1]=tokens
                        token_pages.append({"page":index+1,"tokens":[{"text":t.text,"confidence":t.confidence,"box":t.box,"engine":t.engine} for t in tokens]})
                page_texts.append(text)
        except ValueError:
            raise
        except RuntimeError:
            raise
        except Exception as exc:
            raise ValueError("Unreadable or corrupt PDF") from exc
        finally:
            if pdf_doc is not None:
                pdf_doc.close()
            if reader is not None:
                try:
                    reader.stream.close()
                except Exception:
                    pass
        raw_text="\n".join(page_texts); parsed=parse_result_text(raw_text)
        if tokens_by_page:
            _annotate_pdf_candidates_by_page(parsed,page_texts,tokens_by_page)
        return {"filename":filename,"document_type":"pdf","page_count":len(reader.pages),"raw_text":raw_text,**parsed,"ocr_pages":token_pages,"ocr_provider":"local" if tokens_by_page else "embedded_text","message":"Extracted text and OCR fields are candidates only. Verify all fields against the original result."}
    if suffix in {".png",".jpg",".jpeg",".webp",".bmp"}:
        tokens=_ocr_tokens(validate_image(data)); raw_text=tokens_to_text(tokens); parsed=_annotate_candidates(parse_result_text(raw_text),tokens)
        return {"filename":filename,"document_type":"image","page_count":1,"raw_text":raw_text,**parsed,"tokens":[{"text":t.text,"confidence":t.confidence,"box":t.box,"engine":t.engine} for t in tokens],"ocr_provider":tokens[0].engine if tokens else "local","message":"OCR tokens and parsed fields are unverified candidates. Confirm course codes, grades and semester manually."}
    raise ValueError("Only PDF, PNG, JPG, JPEG, WEBP and BMP files are supported")
