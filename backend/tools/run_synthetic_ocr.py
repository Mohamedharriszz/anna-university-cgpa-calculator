"""Run the 10 synthetic PNGs against AURA's deployed OCR endpoint.

Requires: pip install requests pillow
Usage: AURA_API_URL=https://... python backend/tools/run_synthetic_ocr.py
No CGPA calculation endpoint is called. Metrics use multiset row matching so
duplicate course rows are counted without relying on OCR output order.
"""
from __future__ import annotations
import json, os, sys
from collections import Counter
from pathlib import Path
import requests

ROOT=Path(__file__).resolve().parents[2]
ARTIFACTS=ROOT/"artifacts/synthetic_ocr_10"
API=os.getenv("AURA_API_URL","https://anna-university-cgpa-api.onrender.com").rstrip("/")


def norm(value):
    return str(value or "").strip().upper()


def row_counter(rows, expected=False):
    if expected:
        return Counter((norm(row["subject_code"]), norm(row["grade"])) for row in rows)
    return Counter((norm(row.get("course_code_candidate")), norm(row.get("grade_candidate"))) for row in rows)


def score_rows(expected, predicted):
    """Return exact course-code+grade multiset metrics, preserving duplicates."""
    truth=row_counter(expected, expected=True)
    found=row_counter(predicted)
    tp=sum((truth & found).values())
    fp=sum((found - truth).values())
    fn=sum((truth - found).values())
    precision=tp/(tp+fp) if tp+fp else 0.0
    recall=tp/(tp+fn) if tp+fn else 0.0
    f1=2*precision*recall/(precision+recall) if precision+recall else 0.0
    code_truth=Counter(code for code,_ in truth.elements())
    code_found=Counter(code for code,_ in found.elements())
    code_tp=sum((code_truth & code_found).values())
    return {
        "exact_row_true_positives":tp,
        "exact_row_false_positives":fp,
        "exact_row_false_negatives":fn,
        "row_precision":round(precision,6),
        "row_recall":round(recall,6),
        "row_f1":round(f1,6),
        "course_code_precision":round(code_tp/sum(code_found.values()),6) if code_found else 0.0,
        "course_code_recall":round(code_tp/sum(code_truth.values()),6) if code_truth else 0.0,
    }


def main():
    manifest=json.loads((ARTIFACTS/"ground_truth.json").read_text(encoding="utf-8"))
    report=[]
    for item in manifest["images"]:
        path=ARTIFACTS/item["image"]
        with path.open("rb") as fh:
            response=requests.post(f"{API}/api/v1/extract",files={"file":(path.name,fh,"image/png")},timeout=180)
        response.raise_for_status()
        payload=response.json()
        predicted=payload.get("course_candidates",[])
        expected=item["expected_rows"]
        metrics=score_rows(expected,predicted)
        report.append({
            "image":item["image"],"condition":item["condition"],"session":item["session"],
            "expected_rows":len(expected),"predicted_rows":len(predicted),
            **metrics,
            "ocr_provider":payload.get("ocr_provider"),
            "review_required":payload.get("review_required"),
            "classification":"synthetic_regression_not_independent_validation"
        })
    totals={key:sum(row[key] for row in report) for key in (
        "exact_row_true_positives","exact_row_false_positives","exact_row_false_negatives")}
    tp,fp,fn=(totals["exact_row_true_positives"],totals["exact_row_false_positives"],totals["exact_row_false_negatives"])
    precision=tp/(tp+fp) if tp+fp else 0.0
    recall=tp/(tp+fn) if tp+fn else 0.0
    f1=2*precision*recall/(precision+recall) if precision+recall else 0.0
    total_expected=sum(row["expected_rows"] for row in report)
    output={
        "dataset_id":manifest["dataset_id"],
        "classification":manifest["classification"],
        "images_tested":len(report),
        "expected_rows":total_expected,
        "predicted_rows":sum(row["predicted_rows"] for row in report),
        **totals,
        "row_precision":round(precision,6),
        "row_recall":round(recall,6),
        "row_f1":round(f1,6),
        "results":report
    }
    (ARTIFACTS/"ocr_report.json").write_text(json.dumps(output,indent=2),encoding="utf-8")
    print(json.dumps(output,indent=2))
    if len(report)!=10:
        return 2
    return 0


if __name__=="__main__":
    sys.exit(main())
