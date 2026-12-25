"""Generate 10 synthetic Anna University result-sheet OCR stress images.

These are rendered from the existing human-transcribed 6-screenshot fixture.
They are regression/robustness fixtures, NOT independent validation data.
"""
from __future__ import annotations
import argparse, json, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from io import BytesIO

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_LABELS = ROOT / "backend/tests/fixtures/anna_real_results_ground_truth.json"
DEFAULT_OUT = ROOT / "artifacts/synthetic_ocr_10"

def font(size):
    for candidate in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                      "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"):
        try: return ImageFont.truetype(candidate, size)
        except OSError: pass
    return ImageFont.load_default()

def render(exam, index):
    rows = exam["rows"]
    width, row_h, top = 1500, 48, 190
    height = top + row_h * (len(rows) + 2) + 60
    im = Image.new("RGB", (width, height), "#ffffff")
    d = ImageDraw.Draw(im)
    title, body, small = font(36), font(24), font(21)
    d.text((55, 30), "ANNA UNIVERSITY - GRADE / RESULT STATEMENT", fill="#111111", font=title)
    d.text((55, 88), f"EXAMINATION: {exam['session']}     SEMESTER RESULT RECORD", fill="#222222", font=body)
    d.text((55, 135), "SYNTHETIC TEST DOCUMENT - NO STUDENT IDENTIFIERS", fill="#555555", font=small)
    headers = ("SEMESTER", "COURSE CODE", "GRADE", "RESULT")
    xs = (65, 390, 880, 1120)
    d.rectangle((45, top, width-45, top+row_h), outline="#333333", width=2)
    for x, value in zip(xs, headers): d.text((x, top+10), value, fill="#111111", font=body)
    for n, row in enumerate(rows):
        y = top + row_h*(n+1)
        d.line((45,y,width-45,y), fill="#777777", width=1)
        values = (str(row["semester"]), row["subject_code"], row["grade"], row["result"])
        for x, value in zip(xs, values): d.text((x,y+10), value, fill="#111111", font=body)
    d.rectangle((45,top,width-45,top+row_h*(len(rows)+1)), outline="#333333", width=2)
    d.text((55,height-42), "Synthetic OCR robustness fixture | labels retained separately", fill="#555555", font=small)

    # Deterministic image-quality conditions, one per image.
    if index == 1: im = im.resize((900, int(height*0.6)), Image.Resampling.LANCZOS)
    elif index == 2: im = im.rotate(2, expand=True, fillcolor="white")
    elif index == 3: im = im.filter(ImageFilter.GaussianBlur(1.35))
    elif index == 4: im = ImageEnhance.Contrast(im).enhance(0.48)
    elif index == 5:
        overlay = Image.new("RGB", im.size, "#e8e4d8")
        im = Image.blend(im, overlay, 0.28)
    elif index == 6:
        buf=BytesIO(); im.save(buf,format="JPEG",quality=28); buf.seek(0); im=Image.open(buf).convert("RGB")
    elif index == 7:
        rng=random.Random(1700+index); pix=im.load()
        for _ in range(max(1, im.width*im.height//450)):
            x=rng.randrange(im.width); y=rng.randrange(im.height)
            pix[x,y]=(rng.randrange(256),)*3
    elif index == 8: im=im.crop((20,12,im.width-18,im.height-10))
    elif index == 9:
        im=im.rotate(-1.5,expand=True,fillcolor="#f4f4f4")
        im=ImageEnhance.Contrast(im).enhance(0.65).filter(ImageFilter.GaussianBlur(0.55))
    return im

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--labels",type=Path,default=DEFAULT_LABELS)
    p.add_argument("--out",type=Path,default=DEFAULT_OUT)
    a=p.parse_args()
    fixture=json.loads(a.labels.read_text(encoding="utf-8"))
    exams=fixture["examinations"]
    a.out.mkdir(parents=True,exist_ok=True)
    manifest=[]
    for i in range(10):
        exam=exams[i % len(exams)]
        name=f"synthetic_{i+1:02d}.png"
        render(exam,i).save(a.out/name,optimize=True)
        manifest.append({
            "image":name,"condition":["clean","low_resolution","rotated","blurred","low_contrast",
            "uneven_tone","jpeg_compressed","salt_noise","cropped","combined_degradation"][i],
            "session":exam["session"],"expected_rows":exam["rows"],
            "dataset_class":"synthetic_regression_not_independent_validation"
        })
    (a.out/"ground_truth.json").write_text(json.dumps({
        "dataset_id":"aura-synthetic-10-v1",
        "source_fixture":str(a.labels),
        "classification":"Synthetic robustness/regression only; not independent validation (not independent OCR validation).",
        "images":manifest
    },indent=2),encoding="utf-8")
    print(json.dumps({"generated_images":10,"output":str(a.out),"labels":sum(len(x["expected_rows"]) for x in manifest),
      "classification":"synthetic_only"},indent=2))

if __name__=="__main__": main()
