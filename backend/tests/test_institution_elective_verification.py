from copy import deepcopy

from app.services.catalogue import load_catalogue, lookup_course
from app.services.verifier import verify_course


def test_university_elective_option_is_not_treated_as_college_offering_or_registration():
    catalogue = load_catalogue("r2017")
    group = catalogue["elective_catalogues"][0]
    option = group["options"][0]
    ruleset = {"id": catalogue["ruleset_id"], "enabled": True, "grade_points": {"A": 8}}
    record = {
        "course_code": option["course_code"],
        "grade": "A",
        "credits": float(option["credits"]),
        "semester": group["semester"],
    }

    result = verify_course(record, catalogue, ruleset)
    assert result.valid is False
    assert "institution-specific elective offering is not verified" in result.errors
    assert "student elective registration is not verified" in result.errors


def test_elective_verification_requires_both_institution_offer_and_student_registration():
    catalogue = deepcopy(load_catalogue("r2017"))
    group = catalogue["elective_catalogues"][0]
    option = group["options"][0]
    option["institution_offering_verified"] = True
    option["student_registration_verified"] = True
    ruleset = {"id": catalogue["ruleset_id"], "enabled": True, "grade_points": {"A": 8}}
    record = {
        "course_code": option["course_code"],
        "grade": "A",
        "credits": float(option["credits"]),
        "semester": group["semester"],
    }

    result = verify_course(record, catalogue, ruleset)
    assert "institution-specific elective offering is not verified" not in result.errors
    assert "student elective registration is not verified" not in result.errors


def test_elective_lookup_explicitly_reports_institution_validation_required():
    catalogue = load_catalogue("r2017")
    option = catalogue["elective_catalogues"][0]["options"][0]
    result = lookup_course(option["course_code"], catalogue_id="r2017")
    assert result["institution_validation_required"] is True
    assert result["institution_offering_verified"] is False
    assert result["student_registration_verified"] is False
    assert result["usable_for_calculation"] is False
