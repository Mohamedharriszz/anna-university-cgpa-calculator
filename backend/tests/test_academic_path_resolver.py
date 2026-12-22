from pathlib import Path

import pytest

from app.services.academic_path_resolver import (
    AcademicPathResolutionError,
    load_academic_path_policy,
    resolve_academic_path,
)


BASE = {
    "institution_type": "non_autonomous_affiliated",
    "study_mode": "full_time",
    "degree": "B.Tech.",
    "programme_code": "AI_DS",
    "department_code": "AI_DS",
    "admission_academic_year": "2024-25",
}


@pytest.mark.parametrize(
    "year,ruleset,curriculum",
    [
        ("2017-18", "AU_R2017_UG", "r2017"),
        ("2020-21", "AU_R2017_UG", "r2017"),
        ("2021-22", "AU_R2021_UG", "r2021"),
        ("2024-25", "AU_R2021_UG", "r2021"),
        ("2025-26", "AU_R2025_UG_AFFILIATED", "r2025_2025_26"),
        ("2026-27", "AU_R2025_UG_AFFILIATED", "r2025_rev1_2026_27"),
    ],
)
def test_cohort_candidates_are_version_specific_and_never_enable_calculation(year, ruleset, curriculum):
    result = resolve_academic_path(**{**BASE, "admission_academic_year": year})
    assert result.supported is True
    assert result.ruleset_id == ruleset
    assert result.curriculum_id == curriculum
    assert result.calculation_enabled is False
    assert result.manual_review_required is True
    assert result.status in {"candidate_only", "transition_manual_review"}


@pytest.mark.parametrize(
    "institution,status",
    [
        ("autonomous", "unsupported_institution_scope"),
        ("autonomous_affiliated", "unsupported_institution_scope"),
        ("university_department", "unsupported_institution_scope"),
        ("unknown", "unsupported_institution_scope"),
    ],
)
def test_unsupported_institution_categories_fail_closed(institution, status):
    result = resolve_academic_path(**{**BASE, "institution_type": institution})
    assert result.supported is False and result.status == status
    assert result.ruleset_id is None and result.calculation_enabled is False


def test_non_ai_ds_programme_and_be_degree_do_not_fall_back_to_ai_ds_catalogue():
    other = resolve_academic_path(**{**BASE, "programme_code": "CSE", "department_code": "CSE"})
    be = resolve_academic_path(**{**BASE, "degree": "B.E."})
    assert other.status == "programme_catalogue_pending" and other.catalogue_id is None
    assert be.status == "programme_catalogue_pending" and be.catalogue_id is None


@pytest.mark.parametrize("year", ["2027-28", "2024-26", "2024", "abcd-ef"])
def test_unknown_or_malformed_cohorts_fail_closed(year):
    result = resolve_academic_path(**{**BASE, "admission_academic_year": year})
    assert result.supported is False
    assert result.status in {"cohort_not_verified", "invalid_admission_academic_year"}


def test_readmission_never_uses_original_cohort_as_automatic_decision():
    missing = resolve_academic_path(**{**BASE, "is_readmitted": True})
    supplied = resolve_academic_path(**{**BASE, "is_readmitted": True, "rejoining_academic_year": "2025-26"})
    assert missing.status == "readmission_evidence_required"
    assert supplied.status == "readmission_manual_review"
    assert supplied.manual_review_required and supplied.calculation_enabled is False


def test_r2025_transition_is_explicitly_routed_to_manual_review():
    first = resolve_academic_path(**{**BASE, "admission_academic_year": "2025-26"})
    continuing = resolve_academic_path(**{**BASE, "admission_academic_year": "2025-26", "current_academic_year": "2026-27"})
    revision = resolve_academic_path(**{**BASE, "admission_academic_year": "2026-27"})
    assert first.status == continuing.status == revision.status == "transition_manual_review"
    assert "Revision 1" in continuing.reason


def test_non_full_time_and_wrong_department_are_not_supported():
    part_time = resolve_academic_path(**{**BASE, "study_mode": "part_time"})
    wrong_department = resolve_academic_path(**{**BASE, "department_code": "CSE"})
    assert part_time.status == "unsupported_study_mode"
    assert wrong_department.status == "programme_catalogue_pending"


def test_policy_rejects_calculation_enablement_and_overlapping_cohorts(tmp_path):
    policy = load_academic_path_policy()
    unsafe = {**policy, "calculation_enabled": True}
    path = tmp_path / "unsafe.json"
    import json
    path.write_text(json.dumps(unsafe), encoding="utf-8")
    with pytest.raises(AcademicPathResolutionError, match="cannot enable"):
        load_academic_path_policy(path)
    overlapping = {**policy, "cohort_rules": [*policy["cohort_rules"], policy["cohort_rules"][0]]}
    path.write_text(json.dumps(overlapping), encoding="utf-8")
    with pytest.raises(AcademicPathResolutionError, match="overlapping"):
        load_academic_path_policy(path)


def test_policy_requires_official_cac_sources():
    policy = load_academic_path_policy()
    policy["cohort_rules"][0]["source_urls"] = ["https://example.com/not-official.pdf"]
    with pytest.raises(AcademicPathResolutionError, match="official CAC"):
        load_academic_path_policy_from_object(policy)


def load_academic_path_policy_from_object(policy):
    # Exercise the same validator without changing the checked-in policy file.
    import json
    from app.services.academic_path_resolver import AcademicPathResolutionError
    from pathlib import Path
    import tempfile
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "policy.json"
        path.write_text(json.dumps(policy), encoding="utf-8")
        return load_academic_path_policy(path)


def test_api_v2_resolver_exposes_candidate_and_safety_gates():
    from fastapi.testclient import TestClient
    from app.main import app
    client = TestClient(app)
    response = client.post("/api/v2/resolve-academic-path", json=BASE)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "candidate_only"
    assert data["catalogue_id"] == "AU_BTECH_AIDS_R2021_REVISED_CURRENT"
    assert data["calculation_enabled"] is False
    assert data["manual_review_required"] is True


def test_api_v2_resolver_rejects_extra_fields():
    from fastapi.testclient import TestClient
    from app.main import app
    client = TestClient(app)
    response = client.post("/api/v2/resolve-academic-path", json={**BASE, "guess_regulation": "R2021"})
    assert response.status_code == 422
