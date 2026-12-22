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

def test_course_schema_normalises_codes_and_grades():
    from app.main import Course

    course = Course(course_code=" cs101 ", grade=" o ", credits=4)
    assert course.course_code == "CS101"
    assert course.grade == "O"


def test_course_schema_rejects_whitespace_only_identifiers():
    response = client.post(
        "/api/v1/calculate",
        json={
            "ruleset_id": "AU_R2021_UG",
            "catalogue_id": "r2021",
            "courses": [
                {
                    "course_code": "   ",
                    "grade": "O",
                    "credits": 4,
                    "semester": 1,
                    "academic_case": "regular",
                }
            ],
        },
    )
    assert response.status_code == 422


def test_request_body_limit_rejects_declared_oversized_request():
    from app.main import MAX_REQUEST_BODY_BYTES

    response = client.post(
        "/api/v1/extract",
        content=b"",
        headers={"content-length": str(MAX_REQUEST_BODY_BYTES + 1)},
    )
    assert response.status_code == 413
    assert "50 MB API limit" in response.json()["detail"]


def test_password_protected_pdf_is_rejected():
    from pypdf import PdfReader, PdfWriter

    source = PdfReader(BytesIO(_pdf("MA3151 Matrices and Calculus A+")))
    writer = PdfWriter()
    writer.append_pages_from_reader(source)
    writer.encrypt("test-password")
    encrypted = BytesIO()
    writer.write(encrypted)

    response = client.post(
        "/api/v1/extract",
        files={"file": ("protected.pdf", encrypted.getvalue(), "application/pdf")},
    )
    assert response.status_code == 400
    assert "Password-protected PDFs" in response.json()["detail"]

def test_streaming_request_limit_rejects_chunked_body_without_content_length():
    import asyncio
    from app.main import RequestBodyLimitMiddleware

    async def app(scope, receive, send):
        while True:
            message = await receive()
            if not message.get("more_body", False):
                break
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    messages = [
        {"type": "http.request", "body": b"123", "more_body": True},
        {"type": "http.request", "body": b"456", "more_body": False},
    ]
    sent = []

    async def receive():
        return messages.pop(0)

    async def send(message):
        sent.append(message)

    async def run():
        middleware = RequestBodyLimitMiddleware(app, max_bytes=5)
        await middleware(
            {"type": "http", "method": "POST", "headers": []},
            receive,
            send,
        )

    asyncio.run(run())
    assert sent[0]["status"] == 413


def test_ocr_runs_off_event_loop_with_two_document_concurrency_cap(monkeypatch):
    import asyncio
    import threading
    import time
    import app.main as main

    active = 0
    maximum = 0
    lock = threading.Lock()

    def fake_extract(filename, data):
        nonlocal active, maximum
        with lock:
            active += 1
            maximum = max(maximum, active)
        time.sleep(0.04)
        with lock:
            active -= 1
        return {"filename": filename}

    async def fake_threadpool(function, *args):
        return await asyncio.to_thread(function, *args)

    monkeypatch.setattr(main, "extract_document", fake_extract)
    monkeypatch.setattr(main, "run_in_threadpool", fake_threadpool)

    async def run():
        return await asyncio.gather(
            *(main._extract_document_bounded(f"file-{i}.pdf", b"data") for i in range(8))
        )

    results = asyncio.run(run())
    assert len(results) == 8
    assert maximum == main.OCR_MAX_CONCURRENT_DOCUMENTS == 2



def test_corrupt_pdf_is_rejected_with_safe_error():
    response = client.post(
        "/api/v1/extract",
        files={"file": ("corrupt.pdf", b"%PDF-1.7\nnot-a-valid-pdf", "application/pdf")},
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Unreadable or corrupt PDF"


def test_batch_rejects_oversized_file_before_ocr():
    from app.services.document_extractor import MAX_UPLOAD_BYTES

    response = client.post(
        "/api/v1/extract/batch",
        files={"files": ("oversized.pdf", b"x" * (MAX_UPLOAD_BYTES + 1), "application/pdf")},
    )
    assert response.status_code == 413
    assert "12 MB per-file limit" in response.json()["detail"]


def test_multi_page_pdf_preserves_page_count_and_text():
    buffer = BytesIO()
    document = canvas.Canvas(buffer)
    document.drawString(40, 750, "SEMESTER V")
    document.drawString(40, 720, "AD3501 Data Analytics A")
    document.showPage()
    document.drawString(40, 750, "SEMESTER VI")
    document.drawString(40, 720, "CS3691 Embedded Systems A+")
    document.save()

    response = client.post(
        "/api/v1/extract",
        files={"file": ("two-semesters.pdf", buffer.getvalue(), "application/pdf")},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["page_count"] == 2
    assert "AD3501" in payload["raw_text"]
    assert "CS3691" in payload["raw_text"]
    assert payload["review_required"] is True


def test_unexpected_batch_failure_does_not_log_filename_or_exception_text(monkeypatch, caplog):
    import app.main as main

    private_filename = "student-register-private-marker.pdf"
    private_exception = "raw-ocr-private-marker"

    def fail_unexpectedly(filename, data):
        raise RuntimeError(private_exception) if False else LookupError(private_exception)

    monkeypatch.setattr(main, "extract_document", fail_unexpectedly)
    response = client.post(
        "/api/v1/extract/batch",
        files={"files": (private_filename, b"safe-test-bytes", "application/pdf")},
    )

    assert response.status_code == 200
    assert response.json()["files"][0]["status"] == "error"
    assert private_filename not in caplog.text
    assert private_exception not in caplog.text
    assert response.json()["files"][0]["error"] == (
        "Unexpected extraction error. Check the image/PDF and retry this file."
    )
