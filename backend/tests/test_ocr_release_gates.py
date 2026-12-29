from PIL import Image, ImageDraw

from app.services.ocr import preprocess_image
from app.services.ocr_runtime import PROMPT
from app.services.result_parser import parse_result_text
from tools.evaluate_ocr import evaluate_records


def test_gemini_prompt_preserves_all_columns_on_faint_tables():
    prompt = PROMPT.upper()
    for field in ("SEMESTER", "COURSE_CODE", "GRADE", "CREDITS", "RESULT"):
        assert field in prompt
    assert "FAINT OR LOW-CONTRAST" in prompt
    assert "[UNCLEAR]" in prompt


def test_low_contrast_preprocessing_expands_text_range_without_binarizing():
    image = Image.new("RGB", (900, 240), (248, 248, 248))
    draw = ImageDraw.Draw(image)
    draw.text((30, 40), "SEMESTER 5 | AD3501 | A | PASS", fill=(155, 155, 155))
    source_minimum, source_maximum = image.convert("L").getextrema()
    processed = preprocess_image(image)
    minimum, maximum = processed.getextrema()
    # The fixture's faint glyphs occupy less than the 1% autocontrast cutoff,
    # so they should become more distinct without requiring pure-black pixels.
    assert minimum < source_minimum
    assert maximum > source_maximum
    assert len(processed.getcolors(maxcolors=256) or []) > 2
    assert processed.mode == "L"


def test_every_parsed_candidate_stays_manual_review_even_when_fields_are_present():
    parsed = parse_result_text("5 AD3501 A PASS")
    assert parsed["candidate_count"] == 1
    row = parsed["course_candidates"][0]
    assert row["semester_candidate"] == 5
    assert row["grade_candidate"] == "A"
    assert row["result_candidate"] == "PASS"
    assert row["requires_manual_review"] is True
    assert parsed["review_required"] is True


def test_held_out_evaluator_scores_result_field_and_missing_values():
    records = [
        {"expected": {"course_code": "AD3501", "grade": "A", "semester": 5, "result": "PASS"},
         "predicted": {"course_code": "AD3501", "grade": "A", "semester": 5, "result": "PASS"}},
        {"expected": {"course_code": "AD3511", "grade": "O", "semester": 5, "result": "PASS"},
         "predicted": {"course_code": "AD3511", "grade": "O", "semester": 5}},
    ]
    metrics = evaluate_records(records)
    assert metrics["result"]["labelled_count"] == 2
    assert metrics["result"]["exact_matches"] == 1
    assert metrics["result"]["missing_predictions"] == 1
    assert metrics["result"]["exact_accuracy"] == 0.5
