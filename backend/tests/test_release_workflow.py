"""Cross-endpoint release smoke tests for the student review workflow.

These tests exercise the supported flow with synthetic data only. They do not
enable official GPA/CGPA calculation or claim browser/device validation.
"""
from io import BytesIO

from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas

from app.main import app
from app.services.document_extractor import page_requires_ocr, _annotate_pdf_candidates_by_page
from app.services.ocr import OCRToken, preprocess_image, MAX_IMAGE_PIXELS
from PIL import Image, ImageDraw


client = TestClient(app)


def _synthetic_result_pdf() -> bytes:
    buffer = BytesIO()
    document = canvas.Canvas(buffer)
    document.drawString(40, 750, "MA3151 Matrices and Calculus A+")
    document.save()
    return buffer.getvalue()


def test_release_smoke_cohort_to_catalogue_to_upload_to_locked_calculation():
    # 1. Confirm the API and AURA frontend are reachable in the test process.
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    home = client.get("/")
    assert home.status_code == 200
    assert "AURA" in home.text
    assert "Calculation remains locked" in home.text or "calculation" in home.text.lower()

    # 2. Resolve a supported admission cohort. Resolution is never approval.
    resolution = client.post(
        "/api/v1/resolve-regulation",
        json={
            "admission_academic_year": "2023-24",
            "institution_type": "non_autonomous_affiliated",
            "programme": "AI_DS",
        },
    )
    assert resolution.status_code == 200
    resolved = resolution.json()
    assert resolved["supported"] is True
    assert resolved["ruleset_id"] == "AU_R2021_UG"
    assert resolved["curriculum_id"] == "r2021"
    assert resolved["calculation_enabled"] is False

    # 3. Check catalogue provenance independently from calculation approval.
    catalogue = client.get("/api/v1/catalogues")
    assert catalogue.status_code == 200
    r2021 = next(item for item in catalogue.json() if item["catalogue_id"] == "AU_BTECH_AIDS_R2021_REVISED_CURRENT")
    assert r2021["source_verified"] is True
    assert r2021["enabled_for_calculation"] is False

    course = client.get("/api/v1/catalogue/ai-ds/r2021/MA3151")
    assert course.status_code == 200
    assert course.json()["credits"] == "4"
    assert course.json()["source_verified"] is True
    assert course.json()["calculation_approved"] is False
    assert course.json()["usable_for_calculation"] is False

    # 4. Upload one synthetic PDF and one unsupported file. A partial failure
    # must be reported without hiding the successful extraction.
    upload = client.post(
        "/api/v1/extract/batch",
        files=[
            ("files", ("synthetic-semester.pdf", _synthetic_result_pdf(), "application/pdf")),
            ("files", ("unsupported.txt", b"not a result document", "text/plain")),
        ],
    )
    assert upload.status_code == 200
    extracted = upload.json()
    assert extracted["file_count"] == 2
    assert extracted["successful_files"] == 1
    assert extracted["candidate_count"] >= 1
    assert [item["status"] for item in extracted["files"]] == ["extracted", "error"]
    assert extracted["review_required"] is True
    assert extracted["submission_audit"]["review_required"] is True
    assert "MA3151" in extracted["files"][0]["result"]["raw_text"]

    # 5. Even a manually declared regular first attempt cannot bypass the
    # disabled regulation/catalogue approval gates.
    calculation = client.post(
        "/api/v1/calculate",
        json={
            "ruleset_id": resolved["ruleset_id"],
            "catalogue_id": resolved["curriculum_id"],
            "courses": [
                {
                    "course_code": "MA3151",
                    "grade": "O",
                    "credits": 4,
                    "semester": 1,
                    "academic_case": "regular",
                }
            ],
        },
    )
    assert calculation.status_code == 422
    assert "Calculation is locked" in calculation.json()["detail"]


def test_release_smoke_unsupported_institution_never_resolves():
    response = client.post(
        "/api/v1/resolve-regulation",
        json={
            "admission_academic_year": "2023-24",
            "institution_type": "autonomous",
            "programme": "AI_DS",
        },
    )
    assert response.status_code == 200
    assert response.json()["supported"] is False
    assert response.json()["calculation_enabled"] is False


def test_release_smoke_catalogue_coverage_is_review_only():
    response = client.get("/api/v1/catalogues/r2021/coverage")
    assert response.status_code == 200
    payload = response.json()
    assert payload["source_verified"] is True
    assert payload["calculation_enabled"] is False
    assert payload["review_required"] is True

def test_release_smoke_cumulative_calculation_also_fails_closed():
    response = client.post(
        "/api/v1/calculate/cgpa",
        json={
            "ruleset_id": "AU_R2021_UG",
            "catalogue_id": "r2021",
            "courses": [
                {
                    "course_code": "MA3151",
                    "grade": "O",
                    "credits": 4,
                    "semester": 1,
                    "academic_case": "regular",
                },
                {
                    "course_code": "CS3591",
                    "grade": "A+",
                    "credits": 3,
                    "semester": 2,
                    "academic_case": "regular",
                },
            ],
        },
    )
    assert response.status_code == 422
    assert "Calculation is locked" in response.json()["detail"]


def test_release_smoke_unknown_catalogue_coverage_is_controlled_404():
    response = client.get("/api/v1/catalogues/not-a-real-catalogue/coverage")
    assert response.status_code == 404
    assert response.json()["detail"] == "Unknown catalogue version"


def test_release_smoke_empty_batch_is_rejected_without_partial_success():
    response = client.post("/api/v1/extract/batch", files=[])
    assert response.status_code in {400, 422}
    if response.status_code == 400:
        assert "at least one result file" in response.json()["detail"].lower()


def test_release_smoke_academic_case_discovery_keeps_exceptions_manual_review_only():
    response = client.get("/api/v1/academic-cases")
    assert response.status_code == 200
    payload = response.json()
    assert payload["supported"] == [
        {"code": "regular", "label": "Regular first attempt"}
    ]
    blocked = {item["code"] for item in payload["manual_review_required"]}
    assert {
        "arrear_repeat",
        "revaluation",
        "withdrawal",
        "readmission",
        "skill_replacement",
        "honours_minor",
        "ncc",
        "value_added",
    }.issubset(blocked)


def test_release_smoke_frontend_served_by_same_application_exposes_locked_flow():
    response = client.get("/")
    assert response.status_code == 200
    html = response.text
    for marker in (
        'id="admissionYear"',
        'id="institutionType"',
        'id="files"',
        'id="review"',
        'id="calculationPanel"',
        "PROVISIONAL ONLY",
        "Not an official Anna University calculation.",
    ):
        assert marker in html



def test_pdf_ocr_fallback_detects_unusable_hidden_text_layers():
    # Scanned PDFs sometimes carry long but unusable hidden text layers.
    assert page_requires_ocr("This is a long hidden text layer without course rows") is True


def test_pdf_ocr_fallback_retries_ambiguous_course_code_text():
    assert page_requires_ocr("MA3I51 Matrices and Calculus A+") is True


def test_pdf_ocr_fallback_skips_pages_with_parseable_course_rows():
    assert page_requires_ocr("MA3151 Matrices and Calculus A+") is False


def test_course_code_ocr_confusions_are_flagged_without_silent_correction():
    from app.services.result_parser import parse_result_text

    result = parse_result_text("MA3I51 Matrices and Calculus A+")
    candidate = result["course_candidates"][0]
    assert candidate["course_code_candidate"] == "MA3I51"
    assert candidate["course_code_status"] == "ambiguous_ocr_characters"
    assert candidate["possible_course_code_corrections"] == ["MA3151"]
    assert candidate["requires_manual_review"] is True


def test_pdf_ocr_fallback_detects_empty_or_short_native_text():
    assert page_requires_ocr("") is True
    assert page_requires_ocr("Page 1") is True



def test_pdf_ocr_confidence_is_scoped_to_the_candidate_source_page():
    parsed = {
        "course_candidates": [
            {
                "course_code_candidate": "MA3151",
                "grade_candidate": "A+",
                "semester_candidate": 1,
                "source_line_number": 1,
            },
            {
                "course_code_candidate": "CS3591",
                "grade_candidate": "O",
                "semester_candidate": 2,
                "source_line_number": 3,
            },
        ]
    }
    # The second page repeats MA3151 with a high OCR score. It must not lend
    # that score to the MA3151 candidate found on the first page.
    tokens_by_page = {
        2: [
            OCRToken("MA3151", 0.99, (10, 10, 70, 30), "tesseract"),
            OCRToken("CS3591", 0.91, (10, 40, 70, 60), "tesseract"),
            OCRToken("O", 0.95, (300, 40, 320, 60), "tesseract"),
        ]
    }
    result = _annotate_pdf_candidates_by_page(
        parsed,
        ["MA3151 Matrices and Calculus A+", "Semester II\nCS3591 Operating Systems O"],
        tokens_by_page,
    )
    first, second = result["course_candidates"]
    assert "ocr_calibration" not in first
    assert second["ocr_calibration"]["course_code"]["confidence"] == 0.91
    assert second["ocr_calibration"]["grade"]["confidence"] == 0.95

def test_ocr_preprocessing_expands_low_contrast_scan_without_binarizing():
    image = Image.new("RGB", (320, 180), (205, 205, 205))
    draw = ImageDraw.Draw(image)
    draw.rectangle((20, 40, 280, 55), fill=(185, 185, 185))
    draw.text((20, 75), "MA3151 A+", fill=(185, 185, 185))
    processed = preprocess_image(image)
    assert processed.mode == "L"
    assert processed.size == (2844, 1600)
    low, high = processed.getextrema()
    assert high - low > 150
    # Preserve grayscale information instead of hard-thresholding to black/white.
    assert len(processed.getcolors(maxcolors=256 * 256) or []) > 2


def test_ocr_preprocessing_never_exceeds_image_pixel_budget():
    image = Image.new("RGB", (6000, 5000), (220, 220, 220))
    processed = preprocess_image(image)
    assert processed.width * processed.height <= MAX_IMAGE_PIXELS
