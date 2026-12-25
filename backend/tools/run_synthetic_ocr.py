"""Run the 10 synthetic PNGs against AURA's deployed OCR endpoint.

Requires: pip install requests pillow
Usage: AURA_API_URL=https://... python backend/tools/run_synthetic_ocr.py
No CGPA calculation endpoint is called. Metrics use multiset matching so
duplicate course rows are counted without relying on OCR output order.
"""
from __future__ import annotations
import json, os, sys
from collections import Counter
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = ROOT / "artifacts/synthetic_ocr_10"
API = os.getenv("AURA_API_URL", "https://anna-university-cgpa-api.onrender.com").rstrip("/")

FIELD_MAP = {
    "course_code": ("subject_code", "course_code_candidate"),
    "grade": ("grade", "grade_candidate"),
    "semester": ("semester", "semester_candidate"),
    "result": ("result", "result_candidate"),
}


def norm(value):
    return str(value or "").strip().upper()


def full_row_counter(rows, expected=False):
    """Count full (semester, course code, grade, result) tuples."""
    if expected:
        return Counter(
            (norm(r["semester"]), norm(r["subject_code"]), norm(r["grade"]), norm(r["result"]))
            for r in rows
        )
    return Counter(
        (norm(r.get("semester_candidate")), norm(r.get("course_code_candidate")),
         norm(r.get("grade_candidate")), norm(r.get("result_candidate")))
        for r in rows
    )


def field_metrics(expected, predicted, field):
    expected_key, predicted_key = FIELD_MAP[field]
    truth = Counter(norm(row.get(expected_key)) for row in expected if norm(row.get(expected_key)))
    found = Counter(norm(row.get(predicted_key)) for row in predicted if norm(row.get(predicted_key)))
    tp = sum((truth & found).values())
    fp = sum((found - truth).values())
    fn = sum((truth - found).values())
    return {
        f"{field}_true_positives": tp,
        f"{field}_false_positives": fp,
        f"{field}_false_negatives": fn,
        f"{field}_precision": round(tp / (tp + fp), 6) if tp + fp else 0.0,
        f"{field}_recall": round(tp / (tp + fn), 6) if tp + fn else 0.0,
    }


def score_rows(expected, predicted):
    """Score exact full-row tuples and each field independently, preserving duplicates."""
    truth = full_row_counter(expected, expected=True)
    found = full_row_counter(predicted)
    tp = sum((truth & found).values())
    fp = sum((found - truth).values())
    fn = sum((truth - found).values())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    metrics = {
        "exact_row_match_fields": ["semester", "course_code", "grade", "result"],
        "exact_row_true_positives": tp,
        "exact_row_false_positives": fp,
        "exact_row_false_negatives": fn,
        "row_precision": round(precision, 6),
        "row_recall": round(recall, 6),
        "row_f1": round(f1, 6),
    }
    for field in FIELD_MAP:
        metrics.update(field_metrics(expected, predicted, field))
    return metrics


def main():
    manifest = json.loads((ARTIFACTS / "ground_truth.json").read_text(encoding="utf-8"))
    report = []
    for item in manifest["images"]:
        path = ARTIFACTS / item["image"]
        with path.open("rb") as fh:
            response = requests.post(
                f"{API}/api/v1/extract",
                files={"file": (path.name, fh, "image/png")},
                timeout=180,
            )
        response.raise_for_status()
        payload = response.json()
        predicted = payload.get("course_candidates", [])
        expected = item["expected_rows"]
        metrics = score_rows(expected, predicted)
        report.append({
            "image": item["image"],
            "condition": item["condition"],
            "session": item["session"],
            "expected_rows": len(expected),
            "predicted_rows": len(predicted),
            **metrics,
            "ocr_provider": payload.get("ocr_provider"),
            "review_required": payload.get("review_required"),
            "classification": "synthetic_regression_not_independent_validation",
        })

    total_keys = ("exact_row_true_positives", "exact_row_false_positives", "exact_row_false_negatives")
    totals = {key: sum(row[key] for row in report) for key in total_keys}
    tp, fp, fn = (totals[key] for key in total_keys)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    output = {
        "dataset_id": manifest["dataset_id"],
        "classification": manifest["classification"],
        "images_tested": len(report),
        "expected_rows": sum(row["expected_rows"] for row in report),
        "predicted_rows": sum(row["predicted_rows"] for row in report),
        **totals,
        "row_precision": round(precision, 6),
        "row_recall": round(recall, 6),
        "row_f1": round(f1, 6),
        "field_metrics": {
            field: {
                key: sum(row[key] for row in report)
                for key in (
                    f"{field}_true_positives",
                    f"{field}_false_positives",
                    f"{field}_false_negatives",
                )
            } | {
                f"{field}_precision": round(
                    sum(row[f"{field}_true_positives"] for row in report)
                    / max(1, sum(row[f"{field}_true_positives"] + row[f"{field}_false_positives"] for row in report)), 6
                ),
                f"{field}_recall": round(
                    sum(row[f"{field}_true_positives"] for row in report)
                    / max(1, sum(row[f"{field}_true_positives"] + row[f"{field}_false_negatives"] for row in report)), 6
                ),
            }
            for field in FIELD_MAP
        },
        "results": report,
    }
    (ARTIFACTS / "ocr_report.json").write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(json.dumps(output, indent=2))
    return 0 if len(report) == 10 else 2


if __name__ == "__main__":
    sys.exit(main())
