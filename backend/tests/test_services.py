import pytest
from decimal import Decimal
from PIL import Image
from io import BytesIO
from app.services.calculator import calculate_gpa, calculate_cgpa, CalculationError
from app.services.calibration import calibrate_confidence
from app.services.verifier import verify_course
from app.services.ocr import validate_image, preprocess_image
FIXTURE={"id":"TEST_ONLY","enabled":True,"grade_points":{"O":"10","A":"8","U":"0"},"calculation_policy":{"excluded_grades":["U"]}}
def test_weighted_gpa(): assert calculate_gpa([{"grade":"O","credits":4},{"grade":"A","credits":3}],FIXTURE)==Decimal("9.14")
def test_excluded_fail_grade(): assert calculate_gpa([{"grade":"O","credits":4},{"grade":"U","credits":3}],FIXTURE)==Decimal("10.00")
def test_cgpa_all_course_credits(): assert calculate_cgpa([[{"grade":"O","credits":4}],[{"grade":"A","credits":4}]],FIXTURE)==Decimal("9.00")
def test_disabled_ruleset():
    with pytest.raises(CalculationError): calculate_gpa([{"grade":"O","credits":4}],{**FIXTURE,"enabled":False})
def test_unknown_grade():
    with pytest.raises(CalculationError): calculate_gpa([{"grade":"Z","credits":4}],FIXTURE)
def test_calibration_conflict(): assert calibrate_confidence(.99,field_type="grade",has_conflict=True).decision=="manual_review"
def test_low_confidence(): assert calibrate_confidence(.65,field_type="grade").decision=="manual_review"
def test_verifier_provenance():
    r=verify_course({"course_code":"CS101","grade":"O","credits":4},{"CS101":{"credits":4,"ruleset_id":"TEST_ONLY"}},FIXTURE)
    assert not r.valid and "course credit provenance is incomplete" in r.errors
def test_image_preprocess():
    out=preprocess_image(Image.new("RGB",(400,300),"white")); assert out.mode=="L" and max(out.size)>=1600
def test_image_validation():
    b=BytesIO(); Image.new("RGB",(10,10)).save(b,format="PNG"); assert validate_image(b.getvalue()).mode=="RGB"
def test_r2025_fractional_grade_point():
    rules={"id":"R2025_TEST","enabled":True,"grade_points":{"B":"6.5","S":"10"},"calculation_policy":{"excluded_grades":[]}}
    assert calculate_gpa([{"grade":"B","credits":2},{"grade":"S","credits":2}],rules)==Decimal("8.25")
def test_official_registry_maps_present_but_disabled():
    import json
    from pathlib import Path
    registry=json.loads((Path(__file__).resolve().parents[1]/"app"/"regulations"/"registry.json").read_text())
    by_id={r["id"]:r for r in registry["rulesets"]}
    assert by_id["AU_R2017_UG"]["grade_points"]["O"]=="10"
    assert by_id["AU_R2021_UG"]["grade_points"]["C"]=="5"
    assert by_id["AU_R2025_UG_AFFILIATED"]["grade_points"]["B"]=="6.5"
    assert all(not r["enabled"] for r in registry["rulesets"])
def test_verifier_numeric_credit_and_versioned_catalogue():
    cat={"ruleset_id":"TEST_ONLY","source_url":"https://example.edu/curriculum.pdf","enabled_for_calculation":False,"courses":[{"course_code":"CS101","credits":"4","source_section":"Semester I","semester":1,"eligible_for_gpa":True}]}
    result=verify_course({"course_code":"CS101","grade":"O","credits":4.0,"semester":1},cat,FIXTURE)
    assert result.valid and result.warnings
def test_client_cannot_exclude_course_using_untrusted_flag():
    result=calculate_gpa([{"grade":"O","credits":4,"exclude_from_gpa":True},{"grade":"A","credits":4}],FIXTURE)
    assert result==Decimal("9.00")
def test_result_parser_candidates_are_review_only():
    from app.services.result_parser import parse_result_text
    parsed=parse_result_text("SEMESTER I\nMA3151 Matrices and Calculus A+ 4\nPH3151 Engineering Physics O 3")
    assert parsed["candidate_count"]==2 and parsed["course_candidates"][0]["grade_candidate"]=="A+"
    assert parsed["course_candidates"][0]["semester_candidate"]==1 and parsed["course_candidates"][0]["requires_manual_review"]
def test_result_parser_roman_semester_detection_longest_first():
    from app.services.result_parser import parse_result_text
    parsed=parse_result_text("SEMESTER IV\nCS3591 Computer Networks A 4\nSEMESTER VII\nAD8701 Deep Learning O 3")
    assert parsed["course_candidates"][0]["semester_candidate"]==4
    assert parsed["course_candidates"][1]["semester_candidate"]==7

def test_field_specific_heuristic_thresholds():
    assert calibrate_confidence(.94,field_type="course_code").decision=="candidate_for_review"
    assert calibrate_confidence(.94,field_type="grade").decision=="manual_review"
    assert calibrate_confidence(.97,field_type="grade").decision=="candidate_for_review"
    assert calibrate_confidence(.97,field_type="credit").decision=="manual_review"
    assert calibrate_confidence(.97,field_type="grade").method=="heuristic_threshold_not_empirically_calibrated"
def test_course_verifier_rejects_ncc_and_wrong_semester():
    rules={**FIXTURE,"enabled":True}
    catalogue={"ruleset_id":"TEST_ONLY","source_url":"https://example.edu/curriculum.pdf","enabled_for_calculation":True,"courses":[{"course_code":"NCC01","credits":"0","source_section":"Semester II","semester":2,"eligible_for_gpa":False},{"course_code":"CS101","credits":"4","source_section":"Semester I","semester":1,"eligible_for_gpa":True}]}
    ncc=verify_course({"course_code":"NCC01","grade":"O","credits":0,"semester":2},catalogue,rules)
    assert not ncc.valid and any("excluded from GPA" in e for e in ncc.errors)
    wrong=verify_course({"course_code":"CS101","grade":"O","credits":4,"semester":2},catalogue,rules)
    assert not wrong.valid and "semester does not match the selected curriculum" in wrong.errors

def test_r2017_excludes_ra_and_keeps_w_zero_point_grade():
    rules={"id":"R2017_TEST","enabled":True,"grade_points":{"O":"10","RA":"0","SA":"0","W":"0"},"calculation_policy":{"excluded_grades":["RA"],"result_sheet_only_grades":["SA"]}}
    assert calculate_gpa([{"grade":"O","credits":4},{"grade":"RA","credits":2},{"grade":"W","credits":2}],rules)==Decimal("6.67")
    with pytest.raises(CalculationError, match="appears only on the result sheet"):
        calculate_gpa([{"grade":"SA","credits":2}],rules)
def test_r2021_excludes_u_and_keeps_wd_zero_point():
    rules={"id":"R2021_TEST","enabled":True,"grade_points":{"O":"10","U":"0","SA":"0","WD":"0"},"calculation_policy":{"excluded_grades":["U"],"result_sheet_only_grades":["SA"]}}
    assert calculate_gpa([{"grade":"O","credits":4},{"grade":"U","credits":2},{"grade":"WD","credits":2}],rules)==Decimal("6.67")
    with pytest.raises(CalculationError, match="appears only on the result sheet"):
        calculate_gpa([{"grade":"SA","credits":2}],rules)
def test_r2025_zero_point_grades_remain_in_registered_course_average():
    rules={"id":"R2025_TEST","enabled":True,"grade_points":{"S":"10","U":"0","SA":"0","WC":"0"},"calculation_policy":{"excluded_grades":[]}}
    assert calculate_gpa([{"grade":"S","credits":4},{"grade":"U","credits":2},{"grade":"SA","credits":2},{"grade":"WC","credits":2}],rules)==Decimal("4.00")

def test_result_parser_supports_r2025_course_code_format():
    from app.services.result_parser import parse_result_text
    parsed=parse_result_text("SEMESTER I\nMA25C01 Applied Calculus S 4\nCS25C01 Computer Programming C 3\nAD25201 Python for Data Science A+ 4")
    codes=[x["course_code_candidate"] for x in parsed["course_candidates"]]
    assert codes==["MA25C01","CS25C01","AD25201"]
    assert parsed["course_candidates"][0]["grade_candidate"]=="S"

@pytest.mark.parametrize("credits", ["NaN", "Infinity", "-Infinity"])
def test_calculator_rejects_non_finite_credits(credits):
    with pytest.raises(CalculationError):
        calculate_gpa([{"grade":"O","credits":credits}],FIXTURE)

@pytest.mark.parametrize("grade_point", ["NaN", "Infinity", "-1"])
def test_calculator_rejects_invalid_grade_points(grade_point):
    rules={"id":"INVALID_TEST","enabled":True,"grade_points":{"O":grade_point},"calculation_policy":{"excluded_grades":[]}}
    with pytest.raises(CalculationError):
        calculate_gpa([{"grade":"O","credits":3}],rules)

def test_special_case_gate_fails_closed_for_nonstandard_attempts():
    from app.services.special_cases import validate_academic_case
    assert validate_academic_case("regular").accepted
    for case in ("arrear_repeat","revaluation","withdrawal","dropped_course","readmission","skill_replacement","honours_minor","ncc","value_added","off_campus_transfer","additional_course_substitution"):
        result=validate_academic_case(case)
        assert not result.accepted and result.code==case and result.message


def test_unknown_academic_case_requires_manual_review():
    from app.services.special_cases import validate_academic_case
    result=validate_academic_case("invented_case")
    assert not result.accepted and result.code=="unknown"

def test_ocr_evaluation_harness_reports_field_accuracy_and_course_code_cer():
    from tools.evaluate_ocr import evaluate_records, levenshtein
    assert levenshtein("MA3151","MA315I")==1
    metrics=evaluate_records([
        {"expected":{"course_code":"MA3151","grade":"A+","semester":1},"predicted":{"course_code":"MA3151","grade":"A+","semester":1}},
        {"expected":{"course_code":"PH3151","grade":"O","semester":2},"predicted":{"course_code":"PH315I","grade":"A","semester":None}},
    ])
    assert metrics["course_code"]["exact_accuracy"]==0.5
    assert metrics["grade"]["exact_accuracy"]==0.5
    assert metrics["semester"]["missing_predictions"]==1
    assert metrics["course_code"]["character_error_rate"]>0

def test_verifier_requires_semester_for_fixed_semester_course():
    catalogue={"ruleset_id":"TEST_ONLY","source_url":"https://example.edu/curriculum.pdf","courses":[{"course_code":"CS101","credits":"4","source_section":"Semester I","semester":1,"eligible_for_gpa":True}]}
    result=verify_course({"course_code":"CS101","grade":"O","credits":4},catalogue,FIXTURE)
    assert not result.valid
    assert "semester is required to verify the course against the selected curriculum" in result.errors


@pytest.mark.parametrize("semester", [1.5, True, "1.5", 0, 9])
def test_verifier_rejects_invalid_catalogue_semester_values(semester):
    catalogue={"ruleset_id":"TEST_ONLY","source_url":"https://example.edu/curriculum.pdf","courses":[{"course_code":"CS101","credits":"4","source_section":"Semester I","semester":semester,"eligible_for_gpa":True}]}
    result=verify_course({"course_code":"CS101","grade":"O","credits":4,"semester":1},catalogue,FIXTURE)
    assert not result.valid
    assert "catalogue contains an invalid semester value" in result.errors


def test_verifier_rejects_catalogue_without_semester_metadata():
    catalogue={"ruleset_id":"TEST_ONLY","source_url":"https://example.edu/curriculum.pdf","courses":[{"course_code":"CS101","credits":"4","source_section":"Semester I","eligible_for_gpa":True}]}
    result=verify_course({"course_code":"CS101","grade":"O","credits":4,"semester":1},catalogue,FIXTURE)
    assert not result.valid and "catalogue semester metadata is incomplete" in result.errors

@pytest.mark.parametrize("eligibility", ["false", "true", 0, 1, "yes"])
def test_verifier_rejects_non_boolean_gpa_eligibility(eligibility):
    catalogue={"ruleset_id":"TEST_ONLY","source_url":"https://example.edu/curriculum.pdf","courses":[{"course_code":"CS101","credits":"4","source_section":"Semester I","semester":1,"eligible_for_gpa":eligibility}]}
    result=verify_course({"course_code":"CS101","grade":"O","credits":4,"semester":1},catalogue,FIXTURE)
    assert not result.valid
    assert "course GPA eligibility metadata must be an explicit boolean" in result.errors

def test_affiliated_cohort_regulation_resolver():
    from app.services.regulation_resolver import resolve_affiliated_cohort
    expected={
        "2017-18":("AU_R2017_UG","r2017"),
        "2020-21":("AU_R2017_UG","r2017"),
        "2021-22":("AU_R2021_UG","r2021"),
        "2024-25":("AU_R2021_UG","r2021"),
        "2025-26":("AU_R2025_UG_AFFILIATED","r2025_2025_26"),
        "2026-27":("AU_R2025_UG_AFFILIATED","r2025_rev1_2026_27"),
    }
    for year, mapping in expected.items():
        result=resolve_affiliated_cohort(year,"non_autonomous_affiliated")
        assert result.supported and (result.ruleset_id,result.curriculum_id)==mapping
        assert result.status==("mapping_only_transition_review_required" if year in {"2025-26","2026-27"} else "mapping_only_calculation_disabled")
    assert not resolve_affiliated_cohort("2027-28","non_autonomous_affiliated").supported
    assert not resolve_affiliated_cohort("2025-26","autonomous_affiliated").supported
    assert not resolve_affiliated_cohort("2025-26","university_department").supported


def test_r2017_ai_ds_draft_catalogue_semester_totals_and_safety_gate():
    import json
    from pathlib import Path
    from decimal import Decimal
    path=Path(__file__).resolve().parents[1]/"app"/"data"/"ai_ds_r2017_pending.json"
    catalogue=json.loads(path.read_text(encoding="utf-8"))
    assert catalogue["ruleset_id"]=="AU_R2017_UG"
    assert catalogue["enabled_for_calculation"] is False
    assert catalogue["total_programme_credits"]==183
    totals={str(semester):Decimal("0") for semester in range(1,9)}
    codes=[]
    for row in catalogue["courses"]:
        assert row["semester"] in range(1,9)
        assert row["source_pdf_page"] in range(3,7)
        assert row["source_url"]==catalogue["source_url"]
        assert type(row["eligible_for_gpa"]) is bool
        totals[str(row["semester"])]+=Decimal(row["credits"])
        if row["course_code"]:
            codes.append(row["course_code"])
    assert len(codes)==len(set(codes))
    assert totals=={str(k):Decimal(str(v)) for k,v in catalogue["official_semester_credit_totals"].items()}
    assert sum(totals.values())==Decimal("183")
    assert len(catalogue["elective_catalogues"])==7
    elective_groups={group["slot"]:group for group in catalogue["elective_catalogues"]}
    assert len(elective_groups["OE-I"]["options"])==24
    assert len(elective_groups["OE-II"]["options"])==26
    oe2={row["course_code"]:row for row in elective_groups["OE-II"]["options"]}
    assert oe2["OEC753"]["credits"]=="4"
    assert all(len(elective_groups[slot]["options"])==5 for slot in ("PE-I","PE-II","PE-III","PE-IV","PE-V"))
    elective_codes=[]
    for group in catalogue["elective_catalogues"]:
        assert group["source_url"].startswith("https://")
        assert group["source_pdf_page"]>0
        for option in group["options"]:
            assert option["course_code"] and option["title"]
            assert Decimal(option["credits"])>0
            elective_codes.append(option["course_code"])
    assert len(elective_codes)==len(set(elective_codes))

def test_r2017_elective_code_lookup_returns_slot_and_provenance():
    from app.services.catalogue import lookup_course
    pe=lookup_course("AD8001",catalogue_id="r2017")
    oe=lookup_course("OCE551",catalogue_id="r2017")
    assert pe["elective_slot"]=="PE-I" and pe["semester"]==4 and pe["credits"]=="3"
    assert oe["elective_slot"]=="OE-I" and oe["semester"]==5 and oe["credits"]=="3"
    assert pe["source_verified"] is True and pe["verified"] is True
    assert pe["calculation_approved"] is False and pe["usable_for_calculation"] is False
    assert oe["source_url"].endswith("08.%20AIDS.pdf")

def test_r2017_elective_verifier_checks_selected_semester_and_provenance():
    import json
    from pathlib import Path
    catalogue=json.loads((Path(__file__).resolve().parents[1]/"app"/"data"/"ai_ds_r2017_pending.json").read_text())
    rules={"id":"AU_R2017_UG","enabled":True,"grade_points":{"O":"10"}}
    valid=verify_course({"course_code":"AD8001","grade":"O","credits":3,"semester":4},catalogue,rules)
    wrong_semester=verify_course({"course_code":"AD8001","grade":"O","credits":3,"semester":5},catalogue,rules)
    assert not valid.valid
    assert "institution-specific elective offering is not verified" in valid.errors
    assert "student elective registration is not verified" in valid.errors
    assert not wrong_semester.valid
    assert "semester does not match the selected curriculum" in wrong_semester.errors



def test_live_tesseract_smoke_extracts_synthetic_course_code():
    import shutil
    import pytest
    from PIL import ImageDraw, ImageFont
    from app.services.ocr import TesseractAdapter, tokens_to_text

    if not shutil.which("tesseract"):
        pytest.skip("Tesseract binary is not installed")
    pytest.importorskip("pytesseract")

    image = Image.new("RGB", (1800, 1200), "white")
    draw = ImageDraw.Draw(image)
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    try:
        font = ImageFont.truetype(font_path, 110)
    except OSError:
        pytest.skip("DejaVu Sans test font is not installed")

    draw.text((100, 150), "SEMESTER I", fill="black", font=font)
    draw.text((100, 380), "MA3151 A+ 4", fill="black", font=font)
    tokens = TesseractAdapter().extract(preprocess_image(image))
    extracted = tokens_to_text(tokens).upper().replace(" ", "")
    assert "MA3151" in extracted
    assert "A+" in extracted



def test_image_validation_rejects_corrupt_and_oversized_pixel_inputs(monkeypatch):
    from app.services import ocr
    with pytest.raises(ValueError, match="Unsupported or corrupt image"):
        validate_image(b"not an image")
    buffer = BytesIO()
    Image.new("RGB", (20, 20), "white").save(buffer, format="PNG")
    monkeypatch.setattr(ocr, "MAX_IMAGE_PIXELS", 100)
    with pytest.raises(ValueError, match="30-megapixel safety limit"):
        validate_image(buffer.getvalue())


def test_document_extractor_rejects_empty_oversized_and_unsupported_uploads():
    from app.services.document_extractor import extract_document, MAX_UPLOAD_BYTES
    with pytest.raises(ValueError, match="empty or exceeds"):
        extract_document("result.pdf", b"")
    with pytest.raises(ValueError, match="empty or exceeds"):
        extract_document("result.pdf", b"x" * (MAX_UPLOAD_BYTES + 1))
    with pytest.raises(ValueError, match="Only PDF"):
        extract_document("result.exe", b"valid bytes")


def test_document_extractor_rejects_corrupt_pdf_without_leaking_parser_error():
    from app.services.document_extractor import extract_document
    with pytest.raises(ValueError, match="Unreadable or corrupt PDF"):
        extract_document("result.pdf", b"%PDF-1.7\nnot a valid pdf")


def test_pdf_render_scale_rejects_invalid_or_extreme_page_dimensions():
    from app.services.document_extractor import pdf_render_scale
    with pytest.raises(ValueError, match="dimensions exceed"):
        pdf_render_scale(0, 100)
    with pytest.raises(ValueError, match="dimensions exceed"):
        pdf_render_scale(10001, 100)
    assert pdf_render_scale(612, 792) > 0
