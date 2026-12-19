import json

import pytest

from tools.evaluate_ocr import evaluate_records, load_jsonl


def test_evaluator_reports_field_exact_accuracy_and_course_code_cer():
    records = [
        {"expected": {"course_code": "MA3151", "grade": "A+", "semester": 1},
         "predicted": {"course_code": "MA3151", "grade": "A+", "semester": 1}},
        {"expected": {"course_code": "CS3591", "grade": "O", "semester": 4},
         "predicted": {"course_code": "CS359I", "grade": "A", "semester": 4}},
        {"expected": {"course_code": "AD3391", "grade": "B+", "semester": 2},
         "predicted": {"course_code": None, "grade": "B+", "semester": None}},
    ]
    result = evaluate_records(records)
    assert result["document_count"] == 3
    assert result["course_code"]["labelled_count"] == 3
    assert result["course_code"]["exact_matches"] == 1
    assert result["course_code"]["missing_predictions"] == 1
    assert result["course_code"]["character_error_rate"] == pytest.approx(7 / 18)
    assert result["grade"]["exact_accuracy"] == pytest.approx(2 / 3)
    assert result["semester"]["exact_accuracy"] == pytest.approx(2 / 3)


def test_evaluator_handles_empty_dataset_without_division_error():
    result = evaluate_records([])
    assert result["document_count"] == 0
    assert result["grade"]["exact_accuracy"] is None
    assert result["course_code"]["character_error_rate"] is None


def test_jsonl_loader_accepts_valid_records(tmp_path):
    path = tmp_path / "labels.jsonl"
    path.write_text(json.dumps({
        "expected": {"course_code": "MA3151", "grade": "A+", "semester": 1},
        "predicted": {"course_code": "MA3151", "grade": "A+", "semester": 1},
    }) + "\n", encoding="utf-8")
    assert len(load_jsonl(path)) == 1


def test_jsonl_loader_rejects_malformed_json(tmp_path):
    path = tmp_path / "bad.jsonl"
    path.write_text("{not-json}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Invalid JSON on line 1"):
        load_jsonl(path)


def test_jsonl_loader_requires_expected_object(tmp_path):
    path = tmp_path / "bad-schema.jsonl"
    path.write_text('{"predicted":{"grade":"O"}}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="must contain an expected object"):
        load_jsonl(path)



def test_evaluator_does_not_coerce_float_semesters_to_integer_labels():
    result = evaluate_records([
        {
            "expected": {"semester": 1.0},
            "predicted": {"semester": 1},
        },
        {
            "expected": {"semester": 1.5},
            "predicted": {"semester": 1},
        },
    ])
    assert result["semester"]["labelled_count"] == 2
    assert result["semester"]["exact_matches"] == 0
    assert result["semester"]["exact_accuracy"] == 0
