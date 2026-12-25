"""Run the 10 synthetic PNGs against AURA's deployed OCR endpoint.

Requires: pip install requests pillow
Usage: AURA_API_URL=https://... python backend/tools/run_synthetic_ocr.py
No CGPA calculation endpoint is called.
"""
from __future__ import annotations
import json, os, sys
from pathlib import Path
import requests

ROOT=Path(__file__).resolve().parents[2]
ARTIFACTS=ROOT/"artifacts/synthetic_ocr_10"
API=os.getenv("AURA_API_URL","https://anna-university-cgpa-api.onrender.com").rstrip("/")
def norm(v): return str(v or "").strip().upper()
def main():
    manifest=json.loads((ARTIFACTS/"ground_truth.json").read_text())
    report=[]
    for item in manifest["images"]:
        path=ARTIFACTS/item["image"]
        with path.open("rb") as fh:
            response=requests.post(f"{API}/api/v1/extract",files={"file":(path.name,fh,"image/png")},timeout=180)
        response.raise_for_status()
        payload=response.json()
        candidates=payload.get("course_candidates",[])
        expected=item["expected_rows"]
        # Match ordered course-code/grade pairs; retain row counts to expose omissions.
        predicted=[(norm(x.get("course_code_candidate")),norm(x.get("grade_candidate"))) for x in candidates]
        truth=[(norm(x["subject_code"]),norm(x["grade"])) for x in expected]
        matches=sum(1 for a,b in zip(predicted,truth) if a==b)
        report.append({
            "image":item["image"],"condition":item["condition"],"session":item["session"],
            "expected_rows":len(truth),"predicted_rows":len(predicted),
            "ordered_row_matches":matches,"row_exact_accuracy":matches/len(truth) if truth else None,
            "ocr_provider":payload.get("ocr_provider"),
            "manual_review_required":payload.get("review_required"),
            "classification":"synthetic_regression_not_independent_validation"
        })
    total_expected=sum(x["expected_rows"] for x in report)
    total_matches=sum(x["ordered_row_matches"] for x in report)
    output={"dataset_id":manifest["dataset_id"],"classification":manifest["classification"],
      "images_tested":len(report),"expected_rows":total_expected,"ordered_row_matches":total_matches,
      "row_exact_accuracy":total_matches/total_expected if total_expected else None,"results":report}
    (ARTIFACTS/"ocr_report.json").write_text(json.dumps(output,indent=2),encoding="utf-8")
    print(json.dumps(output,indent=2))
    if len(report)!=10: return 2
    return 0

if __name__=="__main__": sys.exit(main())
