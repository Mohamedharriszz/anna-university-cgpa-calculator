import json
from pathlib import Path

from app.services.result_parser import parse_result_text


FIXTURE = Path(__file__).parent / "fixtures" / "anna_real_results_ground_truth.json"


def test_six_real_result_screenshots_match_labelled_table_rows():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert fixture["source_count"] == 6

    expected_total = 0
    for examination in fixture["examinations"]:
        lines = ["Semester | Subject Code | Grade | Result"]
        expected = examination["rows"]
        expected_total += len(expected)
        for row in expected:
            lines.append(
                f'{row["semester"]:02d} | {row["subject_code"]} | '
                f'{row["grade"]} | {row["result"]}'
            )

        parsed = parse_result_text("\\n".join(lines))
        actual = parsed["course_candidates"]
        assert len(actual) == len(expected), examination["session"]
        assert [
            (
                item["semester_candidate"],
                item["course_code_candidate"],
                item["grade_candidate"],
                item["result_candidate"],
            )
            for item in actual
        ] == [
            (
                row["semester"],
                row["subject_code"],
                row["grade"],
                row["result"],
            )
            for row in expected
        ], examination["session"]

    assert expected_total == fixture["row_count"] == 61


def test_real_result_benchmark_preserves_o_and_u_ra_without_guessing():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    all_rows = [
        row
        for examination in fixture["examinations"]
        for row in examination["rows"]
    ]
    assert any(row["grade"] == "O" for row in all_rows)
    assert any(row["grade"] == "U" and row["result"] == "RA" for row in all_rows)
