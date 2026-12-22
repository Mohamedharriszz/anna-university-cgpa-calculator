import copy
import json
from pathlib import Path

import pytest

from app.services.reference_registry import (
    ReferenceRegistryError,
    validate_legacy_catalogue,
    validate_registry,
)

DATA = Path(__file__).resolve().parents[1] / "app" / "data"
REGISTRY_PATH = DATA / "reference_registry" / "registry.json"


def load_registry():
    return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))


def load_manifest_catalogue(relative_path):
    return json.loads((REGISTRY_PATH.parent / relative_path).resolve().read_text(encoding="utf-8"))


def test_stage2_manifest_and_all_existing_catalogues_validate():
    result = validate_registry(load_registry(), load_manifest_catalogue)
    assert result == {"catalogues": 4, "catalogues_loaded": 4}


def test_registry_is_scoped_only_to_affiliated_non_autonomous_colleges():
    registry = load_registry()
    assert registry["institution_scope"] == "affiliated_non_autonomous"
    assert set(registry["unsupported_institution_scopes"]) == {"autonomous", "university_department"}
    for scope in ("autonomous", "university_department", "other"):
        invalid = copy.deepcopy(registry)
        invalid["programme_catalogues"][0]["institution_scope"] = scope
        with pytest.raises(ReferenceRegistryError, match="unsupported institution scope"):
            validate_registry(invalid)


def test_registry_fails_closed_and_rejects_calculation_enablement():
    invalid = load_registry()
    invalid["calculation_enabled"] = True
    with pytest.raises(ReferenceRegistryError, match="must not enable"):
        validate_registry(invalid)
    invalid = load_registry()
    invalid["programme_catalogues"][0]["calculation_enabled"] = True
    with pytest.raises(ReferenceRegistryError, match="calculation must remain disabled"):
        validate_registry(invalid)


def test_official_source_and_one_based_pdf_page_are_mandatory():
    catalogue = load_manifest_catalogue("../ai_ds_r2021_extracted.json")
    broken = copy.deepcopy(catalogue)
    broken["courses"][0]["source_pdf_page"] = 0
    with pytest.raises(ReferenceRegistryError, match="positive 1-based"):
        validate_legacy_catalogue(broken)
    broken = copy.deepcopy(catalogue)
    broken["courses"][0]["source_url"] = "http://example.com/source.pdf"
    broken["source_url"] = ""
    with pytest.raises(ReferenceRegistryError, match="official HTTPS"):
        validate_legacy_catalogue(broken)


def test_exact_course_identity_is_unique_within_semester():
    catalogue = load_manifest_catalogue("../ai_ds_r2021_extracted.json")
    broken = copy.deepcopy(catalogue)
    duplicate = copy.deepcopy(next(row for row in broken["courses"] if row.get("course_code")))
    broken["courses"].append(duplicate)
    with pytest.raises(ReferenceRegistryError, match="duplicate course identity"):
        validate_legacy_catalogue(broken)


def test_verified_non_credit_is_distinct_from_unresolved_or_zero_credit_gpa_course():
    catalogue = load_manifest_catalogue("../ai_ds_r2021_extracted.json")
    broken = copy.deepcopy(catalogue)
    row = next(row for row in broken["courses"] if row.get("kind") == "non_credit")
    row["credits"] = "1"
    with pytest.raises(ReferenceRegistryError, match="verified non-credit"):
        validate_legacy_catalogue(broken)


def test_provisional_median_is_never_accepted_as_verified_catalogue_credit():
    catalogue = load_manifest_catalogue("../ai_ds_r2021_extracted.json")
    broken = copy.deepcopy(catalogue)
    broken["courses"][0]["credit_confidence"] = "provisional_median"
    with pytest.raises(ReferenceRegistryError, match="provisional median"):
        validate_legacy_catalogue(broken)


def test_cross_programme_or_regulation_identity_cannot_be_duplicated():
    registry = load_registry()
    duplicate = copy.deepcopy(registry["programme_catalogues"][0])
    duplicate["catalogue_id"] = "OTHER_ID"
    registry["programme_catalogues"].append(duplicate)
    with pytest.raises(ReferenceRegistryError, match="duplicate programme/regulation"):
        validate_registry(registry)


def test_catalogue_and_manifest_regulation_must_match():
    registry = load_registry()
    def wrong_regulation(path):
        data = load_manifest_catalogue(path)
        data["ruleset_id"] = "AU_R2099_UG"
        return data
    with pytest.raises(ReferenceRegistryError, match="regulation mismatch"):
        validate_registry(registry, wrong_regulation)
