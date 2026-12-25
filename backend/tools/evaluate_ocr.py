"""Evaluate OCR extraction against a manually labelled JSONL dataset.

Each line:
{"expected":{"course_code":"MA3151","grade":"A+","semester":1},
 "predicted":{"course_code":"MA3151","grade":"A+","semester":1,"result":"PASS"}}

No sample student data is bundled. Use consented, de-identified local samples.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


FIELDS = ("course_code", "grade", "semester", "result")


def _normalise(field: str, value):
    if value is None:
        return None
    if field == "semester":
        if isinstance(value, bool):
            return str(value).upper()
        if isinstance(value, int):
            return value
        if isinstance(value, str):
            cleaned = value.strip()
            if cleaned.isdigit():
                return int(cleaned)
            return cleaned.upper()
        # Do not silently coerce floats such as 1.0 or 1.5 into a semester.
        return str(value).strip().upper()
    return str(value).strip().upper()


def levenshtein(left: str, right: str) -> int:
    previous = list(range(len(right) + 1))
    for i, a in enumerate(left, start=1):
        current = [i]
        for j, b in enumerate(right, start=1):
            current.append(min(
                current[-1] + 1,
                previous[j] + 1,
                previous[j - 1] + (a != b),
            ))
        previous = current
    return previous[-1]


def evaluate_records(records: list[dict]) -> dict:
    metrics = {}
    for field in FIELDS:
        labelled = [
            row for row in records
            if row.get("expected", {}).get(field) is not None
        ]
        correct = 0
        missing = 0
        edit_distance = 0
        reference_characters = 0
        for row in labelled:
            expected = _normalise(field, row["expected"].get(field))
            predicted_data = row.get("predicted")
            predicted = _normalise(field, predicted_data.get(field) if isinstance(predicted_data, dict) else None)
            if predicted is None or predicted == "":
                missing += 1
            if predicted == expected:
                correct += 1
            if field == "course_code":
                reference = str(expected)
                hypothesis = "" if predicted is None else str(predicted)
                edit_distance += levenshtein(reference, hypothesis)
                reference_characters += len(reference)
        metrics[field] = {
            "labelled_count": len(labelled),
            "exact_matches": correct,
            "missing_predictions": missing,
            "exact_accuracy": (correct / len(labelled)) if labelled else None,
        }
        if field == "course_code":
            metrics[field]["character_error_rate"] = (
                edit_distance / reference_characters if reference_characters else None
            )
    metrics["document_count"] = len(records)
    return metrics


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON on line {line_number}: {exc}") from exc
        if not isinstance(row, dict) or set(row) - {"expected", "predicted"}:
            raise ValueError(f"Line {line_number} must contain only expected and predicted objects")
        expected = row.get("expected")
        predicted = row.get("predicted")
        if not isinstance(expected, dict) or (predicted is not None and not isinstance(predicted, dict)):
            raise ValueError(f"Line {line_number} must contain an expected object and an optional predicted object")
        if set(expected) - set(FIELDS) or (isinstance(predicted, dict) and set(predicted) - set(FIELDS)):
            raise ValueError(f"Line {line_number} contains an unsupported OCR field")
        if not any(value is not None for value in expected.values()):
            raise ValueError(f"Line {line_number} must contain at least one expected field label")
        for field, value in expected.items():
            if value is None:
                continue
            if field in {"course_code", "grade"} and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"Line {line_number} expected {field} must be a non-empty string")
            if field == "semester":
                valid_integer = isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= 8
                valid_text = isinstance(value, str) and value.strip().isdigit() and 1 <= int(value.strip()) <= 8
                if not (valid_integer or valid_text):
                    raise ValueError(f"Line {line_number} expected semester must be an integer from 1 to 8")
        rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, help="Path to labelled OCR JSONL file")
    args = parser.parse_args()
    records = load_jsonl(args.dataset)
    print(json.dumps(evaluate_records(records), indent=2))


if __name__ == "__main__":
    main()
