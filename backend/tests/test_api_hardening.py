from io import BytesIO

from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas

from app.main import app

client = TestClient(app)


def _pdf(text: str) -> bytes:
    buffer = BytesIO()
    document = canvas.Canvas(buffer)
    document.drawString(40, 750, text)
    document.save()
    return buffer.getvalue()


def test_batch_isolates_invalid_file_and_continues_valid_extraction():
    response = client.post(
        "/api/v1/extract/batch",
        files=[
            ("files", ("unsupported.txt", b"not a supported document", "text/plain")),
            ("files", ("semester-one.pdf", _pdf("MA3151 Matrices and Calculus A+"), "application/pdf")),
        ],
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["file_count"] == 2
    assert payload["successful_files"] == 1
    assert payload["candidate_count"] == 1
    assert payload["files"][0]["status"] == "error"
    assert payload["files"][1]["status"] == "extracted"
    assert payload["course_candidates"][0]["filename"] == "semester-one.pdf"
    assert payload["review_required"] is True


def test_single_extract_rejects_file_over_per_file_limit():
    from app.services.document_extractor import MAX_UPLOAD_BYTES

    response = client.post(
        "/api/v1/extract",
        files={"file": ("oversized.pdf", b"x" * (MAX_UPLOAD_BYTES + 1), "application/pdf")},
    )

    assert response.status_code == 400
    assert "12 MB upload limit" in response.json()["detail"]


def test_calculation_request_rejects_unrecognised_nested_course_fields():
    response = client.post(
        "/api/v1/calculate",
        json={
            "ruleset_id": "AU_R2021_UG",
            "courses": [
                {
                    "course_code": "MA3151",
                    "grade": "O",
                    "credits": 4,
                    "semester": 1,
                    "academic_case": "regular",
                    "student_name": "not accepted",
                }
            ],
        },
    )

    assert response.status_code == 422
