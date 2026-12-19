from dataclasses import dataclass
from io import BytesIO
from PIL import Image
@dataclass(frozen=True)
class OCRToken:
    text: str
    confidence: float
    box: tuple[int,int,int,int]|None=None
    engine: str="unknown"
def validate_image(data: bytes, max_bytes: int=12*1024*1024) -> Image.Image:
    if not data or len(data)>max_bytes: raise ValueError("Image is empty or exceeds the 12 MB upload limit")
    try:
        image=Image.open(BytesIO(data)); image.verify(); return Image.open(BytesIO(data)).convert("RGB")
    except Exception as exc: raise ValueError("Unsupported or corrupt image") from exc
def preprocess_image(image: Image.Image) -> Image.Image:
    image=image.convert("L")
    if max(image.size)<1600:
        scale=1600/max(image.size); image=image.resize((int(image.width*scale),int(image.height*scale)))
    return image
class OCREngineUnavailable(RuntimeError): pass
class PaddleOCRAdapter:
    def extract(self,image: Image.Image) -> list[OCRToken]:
        try: import paddleocr
        except ImportError as exc: raise OCREngineUnavailable("Install the optional PaddleOCR extra") from exc
        raise OCREngineUnavailable("PaddleOCR runtime adapter is not configured; OCR remains review-only")
class TesseractAdapter:
    def extract(self,image: Image.Image) -> list[OCRToken]:
        try: import pytesseract
        except ImportError as exc: raise OCREngineUnavailable("Install pytesseract and the Tesseract system binary") from exc
        data=pytesseract.image_to_data(image,output_type=pytesseract.Output.DICT); out=[]
        for i,text in enumerate(data["text"]):
            text=text.strip()
            try: confidence=float(data["conf"][i])/100
            except (TypeError,ValueError): confidence=0
            if text: out.append(OCRToken(text,max(0,min(1,confidence)),engine="tesseract"))
        return out
