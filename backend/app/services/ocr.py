from dataclasses import dataclass
from io import BytesIO
from typing import Any
import math
from PIL import Image,ImageFilter,ImageOps
@dataclass(frozen=True)
class OCRToken:
    text:str
    confidence:float
    box:tuple[int,int,int,int]|None=None
    engine:str="unknown"
class OCREngineUnavailable(RuntimeError): pass
MAX_IMAGE_PIXELS=30_000_000
def validate_image(data:bytes,max_bytes:int=12*1024*1024)->Image.Image:
    if not data or len(data)>max_bytes: raise ValueError("Image is empty or exceeds the 12 MB upload limit")
    try:
        image=Image.open(BytesIO(data))
        if image.width*image.height>MAX_IMAGE_PIXELS: raise ValueError("Image dimensions exceed the 30-megapixel safety limit")
        image.verify(); return Image.open(BytesIO(data)).convert("RGB")
    except ValueError: raise
    except Exception as exc: raise ValueError("Unsupported or corrupt image") from exc
def preprocess_image(image:Image.Image)->Image.Image:
    """Apply conservative contrast and sharpening within the image pixel budget.

    No binarization or geometric rotation is forced: those operations can erase
    faint grade symbols or distort table alignment. Deskew remains a separate,
    measured follow-up rather than an unbounded preprocessing guess.
    """
    image=image.convert("L")
    if max(image.size)<1600:
        requested_scale=1600/min(image.size)
        pixel_budget_scale=math.sqrt(MAX_IMAGE_PIXELS/(image.width*image.height))
        scale=min(requested_scale,pixel_budget_scale)
        if scale>1:
            image=image.resize((max(1,int(image.width*scale)),max(1,int(image.height*scale))),Image.Resampling.LANCZOS)
    # Autocontrast expands a narrow scan range; a small cutoff avoids letting
    # isolated specks dominate. Mild unsharp masking restores softened edges.
    image=ImageOps.autocontrast(image,cutoff=1)
    image=image.filter(ImageFilter.UnsharpMask(radius=1.0,percent=110,threshold=4))
    return image
class PaddleOCRAdapter:
    def __init__(self):
        try: from paddleocr import PaddleOCR
        except ImportError as exc: raise OCREngineUnavailable("PaddleOCR is not installed") from exc
        try: self.engine=PaddleOCR(lang="en")
        except Exception as exc: raise OCREngineUnavailable(f"PaddleOCR could not initialise: {exc}") from exc
    def extract(self,image:Image.Image)->list[OCRToken]:
        import numpy as np
        array=np.asarray(image.convert("RGB"))
        try:
            if hasattr(self.engine,"predict"):
                results=self.engine.predict(array); tokens=[]
                for result in results or []:
                    payload:Any=result
                    if hasattr(result,"json"):
                        payload=result.json
                        if callable(payload): payload=payload()
                    if isinstance(payload,dict) and "res" in payload: payload=payload["res"]
                    if not isinstance(payload,dict): continue
                    texts=payload.get("rec_texts") or []; scores=payload.get("rec_scores") or []; boxes=payload.get("rec_boxes") or payload.get("rec_polys") or []
                    for i,raw in enumerate(texts):
                        text=str(raw).strip()
                        if not text: continue
                        score=float(scores[i]) if i<len(scores) else 0.0; box=None
                        if i<len(boxes):
                            try:
                                coords=boxes[i].tolist() if hasattr(boxes[i],"tolist") else boxes[i]
                                if len(coords)==4 and all(isinstance(v,(int,float)) for v in coords): box=tuple(int(v) for v in coords)
                                else:
                                    flat=[int(v) for pair in coords for v in pair][:8]
                                    if len(flat)>=8: box=(min(flat[0::2]),min(flat[1::2]),max(flat[0::2]),max(flat[1::2]))
                            except (TypeError,ValueError): pass
                        tokens.append(OCRToken(text,max(0,min(1,score)),box,"paddleocr"))
                return tokens
            results=self.engine.ocr(array,cls=True); tokens=[]
            for page in results or []:
                for item in page or []:
                    try:
                        points,(text,score)=item; xs=[int(p[0]) for p in points]; ys=[int(p[1]) for p in points]
                        if str(text).strip(): tokens.append(OCRToken(str(text).strip(),max(0,min(1,float(score))),(min(xs),min(ys),max(xs),max(ys)),"paddleocr"))
                    except (TypeError,ValueError,IndexError): continue
            return tokens
        except Exception as exc: raise OCREngineUnavailable(f"PaddleOCR inference failed: {exc}") from exc
class TesseractAdapter:
    def extract(self,image:Image.Image)->list[OCRToken]:
        try: import pytesseract
        except ImportError as exc: raise OCREngineUnavailable("Install pytesseract and the Tesseract system binary") from exc
        try: data=pytesseract.image_to_data(image,output_type=pytesseract.Output.DICT,config="--psm 6")
        except Exception as exc: raise OCREngineUnavailable(f"Tesseract inference failed: {exc}") from exc
        out=[]
        for i,raw in enumerate(data.get("text",[])):
            text=str(raw).strip()
            if not text: continue
            try: confidence=float(data["conf"][i])/100
            except (KeyError,TypeError,ValueError,IndexError): confidence=0.0
            try:
                x,y=int(data["left"][i]),int(data["top"][i]); w,h=int(data["width"][i]),int(data["height"][i]); box=(x,y,x+w,y+h)
            except (KeyError,TypeError,ValueError,IndexError): box=None
            out.append(OCRToken(text,max(0,min(1,confidence)),box,"tesseract"))
        return out
def tokens_to_text(tokens:list[OCRToken],line_tolerance:int=18)->str:
    positioned=[t for t in tokens if t.box is not None]
    if not positioned: return " ".join(t.text for t in tokens)
    rows=[]
    for token in sorted(positioned,key=lambda t:((t.box[1]+t.box[3])/2,t.box[0])):
        centre=(token.box[1]+token.box[3])/2
        target=next((r for r in rows if abs(r["centre"]-centre)<=line_tolerance),None)
        if target is None: target={"centre":centre,"tokens":[]}; rows.append(target)
        target["tokens"].append(token); target["centre"]=sum((t.box[1]+t.box[3])/2 for t in target["tokens"])/len(target["tokens"])
    return "\n".join(" ".join(t.text for t in sorted(row["tokens"],key=lambda t:t.box[0])) for row in sorted(rows,key=lambda r:r["centre"]))
def confidence_for_token(tokens:list[OCRToken],text:str)->float:
    matches=[t.confidence for t in tokens if t.text.strip().casefold()==text.strip().casefold()]
    return min(matches) if matches else 0.0
