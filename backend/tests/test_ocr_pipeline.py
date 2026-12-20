from io import BytesIO
import types
from PIL import Image
from app.services.ocr import OCRToken,tokens_to_text,TesseractAdapter
def test_tokens_reconstructed_into_rows():
    tokens=[OCRToken("SEMESTER",.99,(10,10,90,30),"test"),OCRToken("IV",.99,(100,10,120,30),"test"),OCRToken("CS3591",.98,(10,50,80,70),"test"),OCRToken("Computer",.98,(90,50,170,70),"test"),OCRToken("Networks",.98,(180,50,260,70),"test"),OCRToken("A",.98,(300,50,315,70),"test")]
    assert tokens_to_text(tokens)=="SEMESTER IV\nCS3591 Computer Networks A"
def test_tesseract_adapter_keeps_boxes_and_confidence(monkeypatch):
    import pytesseract
    monkeypatch.setattr(pytesseract,"image_to_data",lambda *a,**k:{"text":["MA3151",""],"conf":["96.0","-1"],"left":[10,0],"top":[20,0],"width":[70,0],"height":[15,0]})
    tokens=TesseractAdapter().extract(Image.new("RGB",(100,100),"white"))
    assert len(tokens)==1 and tokens[0].box==(10,20,80,35) and tokens[0].confidence==.96
def test_image_extraction_uses_line_layout_and_calibration(monkeypatch):
    import app.services.document_extractor as extractor
    monkeypatch.setattr(extractor,"_ocr_tokens",lambda image:[OCRToken("SEMESTER",.99,(10,10,90,30),"mock"),OCRToken("I",.99,(100,10,110,30),"mock"),OCRToken("MA3151",.98,(10,50,80,70),"mock"),OCRToken("Matrices",.98,(90,50,170,70),"mock"),OCRToken("A+",.96,(180,50,205,70),"mock")])
    b=BytesIO(); Image.new("RGB",(300,100),"white").save(b,format="PNG")
    result=extractor.extract_document("result.png",b.getvalue()); candidate=result["course_candidates"][0]
    assert result["candidate_count"]==1 and candidate["grade_candidate"]=="A+" and candidate["semester_candidate"]==1
    assert candidate["ocr_calibration"]["course_code"]["decision"]=="candidate_for_review"
    assert candidate["ocr_calibration"]["grade"]["confidence"]==.96 and candidate["requires_manual_review"] is True
def test_pdf_page_limit():
    from reportlab.pdfgen import canvas
    b=BytesIO(); c=canvas.Canvas(b)
    for _ in range(31): c.drawString(40,750,"Page"); c.showPage()
    c.save()
    from app.services.document_extractor import extract_document
    try: extract_document("too-many.pdf",b.getvalue())
    except ValueError as exc: assert "30-page limit" in str(exc)
    else: raise AssertionError("Expected page-limit rejection")

def test_scanned_pdf_ocr_tokens_are_calibrated(monkeypatch):
    import app.services.document_extractor as extractor
    from reportlab.pdfgen import canvas
    from app.services.ocr import OCRToken
    b=BytesIO(); c=canvas.Canvas(b); c.drawString(40,750," "); c.save()
    monkeypatch.setattr(extractor,"_ocr_pdf_page",lambda page:("SEMESTER I\nMA3151 Matrices A+",[OCRToken("MA3151",.98,(10,50,80,70),"mock"),OCRToken("A+",.95,(90,50,110,70),"mock")]))
    result=extractor.extract_document("scanned.pdf",b.getvalue())
    candidate=result["course_candidates"][0]
    assert candidate["ocr_calibration"]["course_code"]["confidence"]==.98
    assert candidate["ocr_calibration"]["grade"]["confidence"]==.95

def test_image_pixel_limit(monkeypatch):
    import pytest
    import app.services.ocr as ocr
    monkeypatch.setattr(ocr,"MAX_IMAGE_PIXELS",100)
    b=BytesIO(); Image.new("RGB",(20,20),"white").save(b,format="PNG")
    with pytest.raises(ValueError,match="30-megapixel"):
        ocr.validate_image(b.getvalue())

def test_field_calibration_exposes_heuristic_threshold_not_probability():
    from app.services.calibration import calibrate_confidence
    grade=calibrate_confidence(.94,field_type="grade")
    code=calibrate_confidence(.94,field_type="course_code")
    assert grade.decision=="manual_review" and code.decision=="candidate_for_review"
    assert grade.threshold==.95 and code.threshold==.93
    assert grade.method=="heuristic_threshold_not_empirically_calibrated"

def test_paddleocr_v3_result_adapter(monkeypatch):
    import sys,types
    from app.services.ocr import PaddleOCRAdapter
    class Result:
        json={"res":{"rec_texts":["MA3151","A+"],"rec_scores":[.98,.96],"rec_boxes":[[10,20,80,40],[90,20,120,40]]}}
    class FakeEngine:
        def predict(self,image): return [Result()]
    monkeypatch.setitem(sys.modules,"paddleocr",types.SimpleNamespace(PaddleOCR=lambda **kwargs:FakeEngine()))
    tokens=PaddleOCRAdapter().extract(Image.new("RGB",(200,100),"white"))
    assert [t.text for t in tokens]==["MA3151","A+"]
    assert tokens[0].box==(10,20,80,40) and tokens[0].confidence==.98
def test_paddleocr_v2_result_adapter(monkeypatch):
    import sys,types
    from app.services.ocr import PaddleOCRAdapter
    class FakeEngine:
        def ocr(self,image,cls=True): return [[([[10,20],[80,20],[80,40],[10,40]],("MA3151",.97))]]
    monkeypatch.setitem(sys.modules,"paddleocr",types.SimpleNamespace(PaddleOCR=lambda **kwargs:FakeEngine()))
    tokens=PaddleOCRAdapter().extract(Image.new("RGB",(200,100),"white"))
    assert len(tokens)==1 and tokens[0].text=="MA3151" and tokens[0].box==(10,20,80,40)
def test_paddleocr_failure_falls_back_to_tesseract(monkeypatch):
    import app.services.ocr_runtime as runtime
    import app.services.document_extractor as extractor
    from app.services.ocr import OCREngineUnavailable,OCRToken
    monkeypatch.delenv("GEMINI_API_KEY",raising=False)
    monkeypatch.setenv("OCR_PROVIDER","local")
    monkeypatch.setattr(runtime,"_paddle_engine",lambda:(_ for _ in ()).throw(OCREngineUnavailable("mock paddle unavailable")))
    monkeypatch.setattr(runtime,"_tesseract_engine",lambda:types.SimpleNamespace(extract=lambda image:[OCRToken("MA3151",.98,(10,10,80,30),"tesseract")]))
    tokens=extractor._ocr_tokens(Image.new("RGB",(200,100),"white"))
    assert len(tokens)==1 and tokens[0].engine=="tesseract"

def test_pdf_render_scale_is_bounded():
    import pytest
    from app.services.document_extractor import pdf_render_scale
    assert pdf_render_scale(595,842)<=2.0
    assert pdf_render_scale(2000,2000)==1.5
    with pytest.raises(ValueError,match="dimensions exceed"):
        pdf_render_scale(12000,8000)

def test_pdf_render_scale_respects_pixel_budget_for_extreme_aspect_ratio():
    from app.services.document_extractor import MAX_PDF_RENDER_PIXELS, pdf_render_scale
    width, height = 10000, 100
    scale = pdf_render_scale(width, height)
    assert width * height * scale * scale <= MAX_PDF_RENDER_PIXELS


def test_scanned_pdf_uses_single_gemini_pdf_transcription_when_available(monkeypatch):
    import app.services.document_extractor as extractor
    from reportlab.pdfgen import canvas
    b=BytesIO(); pdf=canvas.Canvas(b); pdf.drawString(40,750," "); pdf.save()
    monkeypatch.setattr(extractor,"extract_pdf_text",lambda data:"PAGE 1\nSEMESTER I\nMA3151 Matrices A+")
    result=extractor.extract_document("scanned.pdf",b.getvalue())
    assert result["ocr_provider"]=="gemini"
    assert result["course_candidates"][0]["course_code_candidate"]=="MA3151"
    assert result["course_candidates"][0]["requires_manual_review"] is True
