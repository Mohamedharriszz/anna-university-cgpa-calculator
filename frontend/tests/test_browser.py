"""Real Chromium browser checks for the AURA Stage 6 frontend.

The frontend is served locally and backend endpoints are stubbed. This verifies
browser rendering and client-side workflow behavior without touching production
or requiring real student records.
"""
import json
import socket
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"


@pytest.fixture(scope="module")
def app_url():
    handler = partial(SimpleHTTPRequestHandler, directory=str(FRONTEND))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


@pytest.fixture
def browser_page(app_url):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(accept_downloads=True)
        page_errors = []
        page.on("pageerror", lambda error: page_errors.append(str(error)))
        page.goto(app_url, wait_until="domcontentloaded")
        # Result rows are intentionally collapsed in the product UI; browser tests
        # that inspect/edit them open the optional manual-review disclosure.
        page.locator("#manualReview").evaluate("(element) => { element.open = true; }")
        yield page, page_errors
        browser.close()


def _mock_api(page):
    page.route(
        "**/api/v1/resolve-regulation",
        lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            body=json.dumps({
                "supported": True,
                "ruleset_id": "AU_R2021_UG",
                "curriculum_id": "r2021",
                "calculation_enabled": False,
                "reason": "Candidate mapping only; calculation remains disabled.",
            }),
        ),
    )
    page.route(
        "**/api/v1/extract",
        lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            body=json.dumps({
                "course_candidates": [{
                    "course_code_candidate": "MA3151",
                    "grade_candidate": "A+",
                    "result_candidate": "PASS",
                    "semester_candidate": 1,
                    "source_line": "MA3151 Matrices and Calculus A+",
                    "source_line_number": 1,
                    "ocr_calibration": {"engine": "synthetic-browser-fixture"},
                }],
                "raw_text": "MA3151 Matrices and Calculus A+",
                "ocr_provider": "synthetic-browser-fixture",
            }),
        ),
    )
    page.route(
        "**/api/v1/extract/batch",
        lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            body=json.dumps({
                "file_count": 1,
                "successful_files": 1,
                "candidate_count": 1,
                "course_candidates": [{
                    "filename": "semester-1.pdf",
                    "course_code_candidate": "MA3151",
                    "grade_candidate": "A+",
                    "semester_candidate": 1,
                    "source_line": "MA3151 Matrices and Calculus A+",
                    "source_line_number": 1,
                    "ocr_calibration": {"engine": "synthetic-browser-fixture"},
                }],
                "files": [{
                    "filename": "semester-1.pdf",
                    "status": "extracted",
                    "result": {"raw_text": "MA3151 Matrices and Calculus A+"},
                }],
                "submission_audit": {"review_required": True, "warnings": []},
            }),
        ),
    )
    page.route(
        "**/api/v1/catalogue/ai-ds/r2021/MA3151",
        lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            body=json.dumps({
                "title": "Matrices and Calculus",
                "credits": "4",
                "source_verified": True,
                "calculation_approved": False,
            }),
        ),
    )


def test_chromium_responsive_layout_and_calculation_lock(browser_page):
    page, page_errors = browser_page
    assert "AURA" in page.title()
    assert page.get_by_role("heading", name="Your academic journey, made clearer.").is_visible()
    assert page.locator("#calculationPanel").get_by_text("PROVISIONAL ONLY").is_visible()
    assert "Not an official Anna University calculation" in page.locator("#calculationPanel").inner_text()
    assert page.locator('label[for="joiningYear"]').count() == 1
    assert page.locator("#institutionType").input_value() == "non_autonomous_affiliated"
    assert page.locator('label[for="institutionType"]').count() == 1
    assert page.locator('label[for="files"]').count() == 1

    page.locator("#joiningYear").focus()
    assert page.evaluate("document.activeElement.id") == "joiningYear"
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.id") == "institutionType"
    assert page.locator("#status").get_attribute("role") == "status"
    assert page.locator("#status").get_attribute("aria-live") == "polite"

    for width, height in [(360, 800), (390, 844), (768, 1024), (1365, 900)]:
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_timeout(80)
        dimensions = page.evaluate(
            "() => ({viewport: innerWidth, document: document.documentElement.scrollWidth})"
        )
        assert dimensions["document"] <= dimensions["viewport"], (
            f"Horizontal page overflow at {width}px: {dimensions}"
        )

    assert page_errors == [], f"Browser JavaScript errors: {page_errors}"


def test_chromium_review_workflow_and_export_safety(browser_page):
    page, page_errors = browser_page
    _mock_api(page)

    # The single-semester card starts disabled until a file is selected.
    upload_card = page.locator("#semesterCards .semester-card").first
    upload_button = upload_card.get_by_role("button", name="Upload & extract")
    assert upload_button.is_disabled()

    # Calculate remains clickable and explains prerequisites instead of silently doing nothing.
    assert page.locator('#calculateEstimate').is_enabled()
    page.locator('#calculateEstimate').click()
    assert 'select your joining year' in page.locator('#calculationStatus').inner_text().lower()

    # Resolve academic context using a deterministic test response.
    page.locator("#joiningYear").select_option("2023")
    assert page.locator("#batchDisplay").inner_text().startswith("2023–2027")
    page.wait_for_function("document.querySelector('#catalogueVersion').value === 'r2021'")
    page.locator("#resolveRegulation").click()
    page.wait_for_function("document.querySelector('#catalogueVersion').value === 'r2021'")
    assert "Calculation remains disabled" in page.locator("#regulationStatus").inner_text()

    upload_card.locator('input[type="file"]').set_input_files({
        "name": "semester-1.pdf",
        "mimeType": "application/pdf",
        "buffer": b"%PDF-1.4 synthetic browser fixture",
    })
    upload_card.get_by_role("button", name="Upload & extract").click()
    row_locator = page.locator("#review tr[data-filename]")
    row_locator.wait_for(timeout=8000)
    row = row_locator.first
    assert row.locator('input[type="text"]').first.input_value() == "MA3151"
    assert page.locator("#raw").is_hidden()
    assert page.get_by_role("button", name="Show original OCR text").is_visible()
    page.get_by_role("button", name="Show original OCR text").click()
    assert page.locator("#raw").is_visible()
    assert "MA3151 Matrices and Calculus A+" in page.locator("#raw").inner_text()
    page.get_by_role("button", name="Hide original OCR text").click()
    assert page.locator("#raw").is_hidden()

    # Catalogue lookup is provenance-only, never calculation approval.
    page.wait_for_function(
        "() => { const row = document.querySelector('#review tr[data-filename]'); return row?.querySelector('td:nth-child(7) input')?.value === '4' && row.querySelector('.lookup-status')?.textContent.includes('official calculation locked'); }"
    )
    assert "Matrices and Calculus" in row.locator("td:nth-child(6)").inner_text()
    assert row.locator("td:nth-child(7) input").input_value() == "4"
    assert "official calculation locked" in row.locator(".lookup-status").inner_text()

    # Extracted rows are selected automatically; manual review is optional.
    page.locator("#manualReview").evaluate("(element) => { element.open = true; }")
    review_checkbox = row.locator('input[type="checkbox"]')
    export_button = page.locator("#exportReview")
    assert review_checkbox.is_checked()
    assert export_button.is_enabled()

    # Any subsequent edit invalidates the prior human confirmation.
    row.locator('input[type="text"]').nth(1).fill("O")
    assert review_checkbox.is_checked() is False
    assert export_button.is_disabled()
    review_checkbox.check()
    assert page.locator("#calculateEstimate").is_enabled()
    page.locator("#calculateEstimate").click()
    assert page.locator("#cgpaValue").inner_text() == "10.00"
    assert page.locator("#semesterResults tr").count() == 1
    assert page.locator("#semesterResults tr").inner_text().endswith("10.00")
    assert "not an official cgpa" in page.locator("#calculationStatus").inner_text().lower()

    # Export must clearly identify the artifact as reviewed OCR, not official CGPA.
    with page.expect_download() as download_info:
        export_button.click()
    download = download_info.value
    payload = json.loads(Path(download.path()).read_text(encoding="utf-8"))
    assert payload["review_status"] == "selected_ocr_candidates_not_human_verified"
    assert payload["records"][0]["grade"] == "O"
    assert "Do not use it as an official CGPA calculation" in payload["warning"]

    page.evaluate("window.print = () => { window.__printCalled = true; }")
    page.locator("#printReview").click()
    assert page.evaluate("window.__printCalled === true")
    assert page_errors == [], f"Browser JavaScript errors: {page_errors}"


def test_chromium_single_file_size_limit(browser_page):
    page, page_errors = browser_page
    card = page.locator("#semesterCards .semester-card").first
    card.locator('input[type="file"]').set_input_files({
        "name": "oversized-semester.pdf",
        "mimeType": "application/pdf",
        "buffer": b"%PDF" + (b"x" * (12 * 1024 * 1024 + 1)),
    })
    card.get_by_role("button", name="Upload & extract").click()
    assert "exceeds the 12 MB limit" in card.locator(".status").inner_text()
    assert page_errors == [], f"Browser JavaScript errors: {page_errors}"


def test_chromium_drag_drop_and_reduced_motion(browser_page):
    page, page_errors = browser_page
    added = page.evaluate(
        """() => {
            const transfer = new DataTransfer();
            transfer.items.add(new File(
                [new Uint8Array([37, 80, 68, 70])],
                "dragged-semester.pdf",
                {type: "application/pdf"}
            ));
            const zone = document.querySelector("#dropZone");
            zone.dispatchEvent(new DragEvent("dragover", {
                bubbles: true, cancelable: true, dataTransfer: transfer
            }));
            const dragClassApplied = zone.classList.contains("drag");
            zone.dispatchEvent(new DragEvent("drop", {
                bubbles: true, cancelable: true, dataTransfer: transfer
            }));
            return {
                count: document.querySelector("#files").files.length,
                fileList: document.querySelector("#fileList").innerText,
                dragClassApplied
            };
        }"""
    )
    assert added["count"] == 1
    assert "dragged-semester.pdf" in added["fileList"]
    assert added["dragClassApplied"] is True

    page.emulate_media(reduced_motion="reduce")
    motion = page.evaluate(
        """() => ({
            scrollBehavior: getComputedStyle(document.documentElement).scrollBehavior,
            transitionDuration: getComputedStyle(document.querySelector(".btn")).transitionDuration
        })"""
    )
    assert motion["scrollBehavior"] == "auto"
    assert motion["transitionDuration"] == "0s"
    assert page_errors == [], f"Browser JavaScript errors: {page_errors}"

@pytest.mark.parametrize("width,height", [(360, 800), (390, 844), (768, 1024)])
def test_chromium_mobile_device_emulation_and_navigation(app_url, width, height):
    """Exercise real Chromium mobile emulation, not only desktop viewport resizing."""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(
            viewport={"width": width, "height": height},
            device_scale_factor=2,
            is_mobile=True,
            has_touch=True,
        )
        page = context.new_page()
        page.goto(app_url, wait_until="domcontentloaded")

        assert page.locator(".mobile-nav").is_visible()
        assert page.locator(".sidebar").is_hidden()
        assert page.locator("#calculationPanel").get_by_text("PROVISIONAL ONLY").is_visible()
        assert page.locator("#status").get_attribute("role") == "status"
        assert page.locator("#status").get_attribute("aria-live") == "polite"

        dimensions = page.evaluate(
            "() => ({viewport: innerWidth, document: document.documentElement.scrollWidth})"
        )
        assert dimensions["document"] <= dimensions["viewport"], (
            f"Mobile document overflow at {width}px: {dimensions}"
        )

        nav = page.locator(".mobile-nav")
        assert nav.get_by_role("link", name="Upload results").is_visible()
        nav.get_by_role("link", name="Upload results").click()
        assert page.url.endswith("#uploadPanel")

        page.locator("#joiningYear").focus()
        assert page.evaluate("document.activeElement.id") == "joiningYear"
        page.keyboard.press("Tab")
        assert page.evaluate("document.activeElement.id") == "institutionType"

        context.close()
        browser.close()

def test_chromium_semester_upload_reports_processing_and_completion(browser_page):
    page, page_errors = browser_page
    page.route(
        "**/api/v1/extract",
        lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            body=json.dumps({
                "course_candidates": [{
                    "course_code_candidate": "MA3151",
                    "grade_candidate": "A+",
                    "result_candidate": "PASS",
                    "semester_candidate": 1,
                    "source_line": "MA3151 A+ PASS",
                    "source_line_number": 1,
                }],
                "raw_text": "MA3151 A+ PASS",
            }),
        ),
    )
    card = page.locator("#semesterCards .semester-card").first
    card.locator('input[type="file"]').set_input_files({
        "name": "semester-1.pdf",
        "mimeType": "application/pdf",
        "buffer": b"%PDF-1.4 synthetic browser fixture",
    })
    card.get_by_role("button", name="Upload & extract").click()
    page.locator("#semesterCards .semester-state.done").wait_for(timeout=8000)
    assert "1 / 1 semesters processed" in page.locator("#semesterProgress").inner_text()
    assert "Semester 1 completed" in page.locator("#semesterStatus").inner_text()
    assert page.locator("#review tr[data-filename]").count() == 1
    assert page_errors == [], f"Browser JavaScript errors: {page_errors}"


def test_chromium_grade_ambiguity_warning_and_valid_grade_status_preservation(browser_page):
    page, page_errors = browser_page
    page.evaluate(
        """() => render({
            course_candidates: [
                {
                    filename: "semester-6.png",
                    course_code_candidate: "MX3689",
                    grade_candidate: null,
                    grade_raw_candidate: "0",
                    grade_review_hint: "OCR grade 0 automatically normalized to O (Outstanding). Original OCR value 0 is preserved; verify against the marksheet.",
                    result_candidate: "PASS",
                    semester_candidate: 6,
                    source_line: "06 | MX3689 | 0 | PASS"
                },
                {
                    filename: "semester-5.png",
                    course_code_candidate: "CCS333",
                    grade_candidate: "O",
                    grade_raw_candidate: "O",
                    result_candidate: "PASS",
                    semester_candidate: 5,
                    source_line: "05 | CCS333 | O | PASS"
                },
                {
                    filename: "semester-5.png",
                    course_code_candidate: "CCS334",
                    grade_candidate: "U",
                    grade_raw_candidate: "U",
                    result_candidate: "RA",
                    semester_candidate: 5,
                    source_line: "05 | CCS334 | U | RA"
                }
            ]
        })"""
    )
    rows = page.locator("#review tr[data-filename]")
    assert rows.count() == 3
    # Candidate rows are grouped in ascending detected-semester order.
    assert rows.nth(0).locator("td").nth(2).locator("input").input_value() == "O"
    assert rows.nth(1).locator("td").nth(2).locator("input").input_value() == "U"
    assert rows.nth(1).locator("td").nth(3).locator("input").input_value() == "RA"
    ambiguous_grade = rows.nth(2).locator("td").nth(2).locator("input")
    assert ambiguous_grade.input_value() == "O"
    assert ambiguous_grade.get_attribute("placeholder") == "Needs verification"
    assert "normalized to O (Outstanding)" in rows.nth(2).locator(".grade-review-hint").inner_text()
    assert ambiguous_grade.evaluate("(el) => el.dataset.rawOcr") == "0"
    assert page_errors == [], f"Browser JavaScript errors: {page_errors}"



def test_unverified_record_click_opens_exact_manual_review_grade_field(browser_page):
    page, page_errors = browser_page
    page.evaluate(
        """() => render({
            course_candidates: [{
                filename: "semester-6.png",
                course_code_candidate: "MX3089",
                grade_candidate: "0",
                grade_raw_candidate: "0",
                grade_review_hint: "OCR read 0; verify the printed letter grade against the original marksheet. Do not auto-correct.",
                result_candidate: "PASS",
                semester_candidate: 6,
                source_line: "06 | MX3089 | 0 | PASS",
                source_line_number: 45
            }]
        })"""
    )
    page.locator("#unverifiedPanel > summary").click()
    review_item = page.locator("#unverifiedList button.unverified-item")
    review_item.wait_for(timeout=5000)
    assert "MX3089 · Semester 6" in review_item.inner_text()
    assert "source line 45" in review_item.inner_text()
    # The warning panel is nested inside Manual Review, so opening its summary opens the parent disclosure too.
    assert page.locator("#manualReview").evaluate("(el) => el.open") is True
    review_item.click()
    assert page.locator("#manualReview").evaluate("(el) => el.open") is True
    row = page.locator('#review tr[data-filename]').first
    grade = row.locator('input[aria-label="Grade for MX3089 · Semester 6"]')
    assert grade.input_value() == "O"
    assert grade.get_attribute("aria-invalid") is None
    assert grade.evaluate("(el) => document.activeElement === el") is True
    assert grade.evaluate("(el) => el.dataset.rawOcr") == "0"
    assert "normalized to O (Outstanding)" in row.locator(".grade-review-hint").inner_text()
    assert row.evaluate("(el) => el.classList.contains('manual-review-target')") is True
    assert page_errors == [], f"Browser JavaScript errors: {page_errors}"


def test_chromium_navigation_active_state(browser_page):
    page, page_errors = browser_page
    links = page.locator(".nav a")
    for index in range(links.count()):
        link = links.nth(index)
        href = link.get_attribute("href")
        link.click()
        assert page.locator(".nav a.active").get_attribute("href") == href
        assert page.locator(".mobile-nav a.active").get_attribute("href") == href
        assert page.locator(".nav a[aria-current='location']").get_attribute("href") == href

    page.set_viewport_size({"width": 360, "height": 800})
    for index in range(page.locator(".mobile-nav a").count()):
        link = page.locator(".mobile-nav a").nth(index)
        href = link.get_attribute("href")
        link.click()
        assert page.locator(".mobile-nav a.active").get_attribute("href") == href
        assert page.locator(".nav a.active").get_attribute("href") == href

    assert page_errors == [], f"Browser JavaScript errors: {page_errors}"


def test_chromium_unrecognised_g_and_h_grades_show_manual_review_warning(browser_page):
    page, page_errors = browser_page
    page.evaluate(
        """() => render({
            course_candidates: [
                {
                    filename: "semester-6.png",
                    course_code_candidate: "CCS353",
                    grade_candidate: "G",
                    grade_raw_candidate: "G",
                    grade_review_hint: "Unrecognised grade token; preserved for manual review only. Confirm the official grade before using it.",
                    result_candidate: "PASS",
                    semester_candidate: 6,
                    source_line: "06 | CCS353 | G | PASS"
                },
                {
                    filename: "semester-6.png",
                    course_code_candidate: "CCS354",
                    grade_candidate: "H",
                    grade_raw_candidate: "H",
                    grade_review_hint: "Unrecognised grade token; preserved for manual review only. Confirm the official grade before using it.",
                    result_candidate: "PASS",
                    semester_candidate: 6,
                    source_line: "06 | CCS354 | H | PASS"
                }
            ]
        })"""
    )
    rows = page.locator("#review tr[data-filename]")
    assert rows.count() == 2
    for index, grade in enumerate(("G", "H")):
        grade_input = rows.nth(index).locator("td").nth(2).locator("input")
        hint = rows.nth(index).locator(".grade-review-hint")
        assert grade_input.input_value() == grade
        assert hint.is_visible()
        assert "manual review only" in hint.inner_text()
        assert hint.evaluate("el => getComputedStyle(el).display") == "block"


def test_chromium_multiple_semester_batch_upload_groups_detected_semesters(browser_page):
    page, page_errors = browser_page
    calls = []

    def extract_one(route):
        payload = route.request.post_data or ""
        filename = "semester-6.pdf" if "semester-6.pdf" in payload else "semester-4.pdf"
        calls.append(filename)
        semester = 6 if filename == "semester-6.pdf" else 4
        code = "CS3691" if semester == 6 else "CS3491"
        grade = "A" if semester == 6 else "O"
        route.fulfill(
            status=200,
            content_type="application/json",
            body=json.dumps({
                "raw_text": f"Semester {semester}",
                "ocr_provider": "test",
                "course_candidates": [{
                    "course_code_candidate": code,
                    "grade_candidate": grade,
                    "result_candidate": "PASS",
                    "semester_candidate": semester,
                    "source_line": f"{code} {grade} PASS",
                    "source_line_number": 1,
                }],
            }),
        )

    page.route("**/api/v1/extract", extract_one)
    assert page.get_by_role("button", name="Single Semester").get_attribute("aria-pressed") == "true"
    assert page.locator("#semesterCards .semester-card").count() == 1

    page.get_by_role("button", name="Multiple Semesters").click()
    assert page.locator("#legacyUpload").is_visible()
    assert page.locator("#semesterCards").is_hidden()
    assert page.locator("#files").get_attribute("multiple") is not None
    page.locator("#files").set_input_files([
        {
            "name": "semester-6.pdf",
            "mimeType": "application/pdf",
            "buffer": b"%PDF-1.4 synthetic semester six",
        },
        {
            "name": "semester-4.pdf",
            "mimeType": "application/pdf",
            "buffer": b"%PDF-1.4 synthetic semester four",
        },
    ])
    assert "2 / 8" in page.locator("#filesMetric").inner_text()
    page.get_by_role("button", name="Extract my results").click()

    rows = page.locator("#review tr[data-filename]")
    rows.nth(1).wait_for(timeout=8000)
    assert len(calls) == 2, "Each file should be extracted through an individual progress-tracked request"
    assert rows.count() == 2
    assert "semester-4.pdf" in rows.nth(0).inner_text()
    assert "semester-6.pdf" in rows.nth(1).inner_text()
    assert rows.nth(0).locator('input[type="number"][aria-label="Editable extracted field"]').input_value() == "4"
    assert rows.nth(1).locator('input[type="number"][aria-label="Editable extracted field"]').input_value() == "6"
    groups = page.locator("#review tr.semester-group")
    assert groups.count() == 2
    assert "Semester 4" in groups.nth(0).inner_text()
    assert "Semester 6" in groups.nth(1).inner_text()
    assert page_errors == [], f"Browser JavaScript errors: {page_errors}"


def test_chromium_deduplicates_same_source_line_but_preserves_repeated_transcript_rows(browser_page):
    page, page_errors = browser_page
    page.evaluate(
        """() => render({
            course_candidates: [
                {
                    filename: "semester-5.png",
                    course_code_candidate: "CCS335",
                    grade_candidate: "A",
                    result_candidate: "PASS",
                    semester_candidate: 5,
                    source_line: "CCS335 A PASS",
                    source_line_number: 10
                },
                {
                    filename: "semester-5.png",
                    course_code_candidate: "CCS335",
                    grade_candidate: "A",
                    result_candidate: "PASS",
                    semester_candidate: 5,
                    source_line: "CCS335 A PASS",
                    source_line_number: 10
                },
                {
                    filename: "semester-5.png",
                    course_code_candidate: "CCS335",
                    grade_candidate: "A",
                    result_candidate: "PASS",
                    semester_candidate: 5,
                    source_line: "CCS335 A PASS",
                    source_line_number: 11
                },
                {
                    filename: "semester-5.png",
                    course_code_candidate: "CCS335",
                    grade_candidate: "B+",
                    result_candidate: "PASS",
                    semester_candidate: 5,
                    source_line: "CCS335 B+ PASS",
                    source_line_number: 12
                },
                {
                    filename: "semester-6.png",
                    course_code_candidate: "CCS335",
                    grade_candidate: "A",
                    result_candidate: "PASS",
                    semester_candidate: 6,
                    source_line: "CCS335 A PASS",
                    source_line_number: 10
                }
            ]
        })"""
    )
    rows = page.locator("#review tr[data-filename]")
    assert rows.count() == 4
    assert rows.nth(0).locator("td").nth(2).locator("input").input_value() == "A"
    assert rows.nth(1).locator("td").nth(2).locator("input").input_value() == "A"
    assert rows.nth(2).locator("td").nth(2).locator("input").input_value() == "B+"
    assert "semester-6.png" in rows.nth(3).inner_text()
    assert "1 exact duplicate OCR row(s) removed" in page.locator("#raw").inner_text()
    assert page_errors == [], f"Browser JavaScript errors: {page_errors}"


def test_chromium_auto_selects_rows_and_uses_visible_median_credit_estimate(browser_page):
    page, page_errors = browser_page
    _mock_api(page)
    page.route(
        "**/api/v1/catalogue/ai-ds/r2021/CS3151",
        lambda route: route.fulfill(
            status=404,
            content_type="application/json",
            body=json.dumps({"detail": "Course not found in the source-verified catalogue"}),
        ),
    )
    page.locator("#joiningYear").select_option("2023")
    page.wait_for_function("document.querySelector('#catalogueVersion').value === 'r2021'")
    page.evaluate(
        """() => render({
            course_candidates: [
                {filename: "semester-1.pdf", course_code_candidate: "MA3151", grade_candidate: "A+", result_candidate: "PASS", semester_candidate: 1},
                {filename: "semester-1.pdf", course_code_candidate: "CS3151", grade_candidate: "O", result_candidate: "PASS", semester_candidate: 1}
            ]
        })"""
    )
    rows = page.locator("#review tr[data-filename]")
    page.wait_for_function(
        "() => document.querySelectorAll('#review tr[data-filename]')[1]?.querySelector('td:nth-child(7) input')?.dataset.creditEstimateMethod === 'median'"
    )
    assert rows.count() == 2
    assert rows.nth(0).locator('input[type="checkbox"]').is_checked()
    assert rows.nth(1).locator('input[type="checkbox"]').is_checked()
    estimated = rows.nth(1).locator("td:nth-child(7) input")
    assert estimated.input_value() == "4"
    assert "Fallback median: 4 credits" in rows.nth(1).locator(".credit-estimate").inner_text()
    assert "provisional estimate" in rows.nth(1).locator(".credit-estimate").inner_text()
    assert "Median fallback applied; provisional only." in rows.nth(1).locator(".lookup-status").inner_text()
    assert page_errors == [], f"Browser JavaScript errors: {page_errors}"

def test_chromium_resolves_repeat_attempts_across_exam_sessions(browser_page):
    page, page_errors = browser_page
    parse_session = page.evaluate("""() => ({
        april: window.AURAParseExamSession("Result for April / May Examination, 2025"),
        nov: window.AURAParseExamSession("Result for Nov. / Dec. Examination, 2025")
    })""")
    assert parse_session["april"]["sortKey"] < parse_session["nov"]["sortKey"]

    resolved = page.evaluate("""() => {
      const session = (label, sortKey) => ({label, sortKey});
      const rows = [
        {course_code_candidate:"GE3251", grade_candidate:"U", result_candidate:"RA", _detectedSemester:2, _examSession:session("April / May 2024", 2024*12+4)},
        {course_code_candidate:"GE3251", grade_candidate:"B+", result_candidate:"PASS", _detectedSemester:2, _examSession:session("April / May 2025", 2025*12+4)},
        {course_code_candidate:"AD3491", grade_candidate:"U", result_candidate:"RA", _detectedSemester:4, _examSession:session("April / May 2025", 2025*12+4)},
        {course_code_candidate:"AD3491", grade_candidate:"A", result_candidate:"PASS", _detectedSemester:4, _examSession:session("Nov / Dec 2025", 2025*12+11)},
        {course_code_candidate:"CCS335", grade_candidate:"A", result_candidate:"PASS", _detectedSemester:5, _examSession:session("Nov / Dec 2025", 2025*12+11)},
        {course_code_candidate:"CCS335", grade_candidate:"A", result_candidate:"PASS", _detectedSemester:5, _examSession:session("Nov / Dec 2025", 2025*12+11)},
        {course_code_candidate:"EX251", grade_candidate:"U", result_candidate:"RA", _detectedSemester:2, _examSession:null},
        {course_code_candidate:"EX251", grade_candidate:"B+", result_candidate:"PASS", _detectedSemester:2, _examSession:null}
      ];
      return window.AURAResolveAttemptCandidates(rows).map(row => ({
        code:row.course_code_candidate, selected:row._autoSelected, needsReview:row._attemptNeedsReview, note:row._attemptNote
      }));
    }""")
    assert [row["selected"] for row in resolved[:2]] == [False, True]
    assert [row["selected"] for row in resolved[2:4]] == [False, True]
    assert [row["selected"] for row in resolved[4:6]] == [True, False]
    assert "earlier examination attempt" in resolved[0]["note"].lower()
    assert "not counted twice" in resolved[5]["note"].lower()
    assert [row["needsReview"] for row in resolved[6:]] == [True, True]
    assert [row["selected"] for row in resolved[6:]] == [False, False]
    assert page_errors == [], f"Browser JavaScript errors: {page_errors}"
