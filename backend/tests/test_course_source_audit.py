import copy
import json
from pathlib import Path
import pytest
from app.services.course_source_audit import CourseSourceAuditError, validate_course_source_audit

DATA = Path(__file__).resolve().parents[1] / "app" / "data"
MANIFEST = DATA / "reference_registry" / "course_source_audit.json"

def read_manifest():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))

def read_catalogue(path):
    return json.loads((DATA / Path(path).name).read_text(encoding="utf-8"))

def test_four_existing_catalogues_and_all_semesters_are_linked():
    assert validate_course_source_audit(read_manifest(), read_catalogue) == {"catalogues_audited": 4, "catalogues_loaded": 4, "course_rows": 302}

def test_calculation_cannot_be_enabled_by_source_audit():
    data = read_manifest()
    data["scope"]["calculation_enabled"] = True
    with pytest.raises(CourseSourceAuditError, match="cannot enable"):
        validate_course_source_audit(data)

def test_only_official_cac_pdf_sources_are_accepted():
    data = read_manifest()
    data["sources"][0]["source_url"] = "https://example.com/catalogue.pdf"
    with pytest.raises(CourseSourceAuditError, match="official CAC PDF"):
        validate_course_source_audit(data)

def test_pdf_page_evidence_must_be_within_document():
    data = read_manifest()
    data["sources"][0]["curriculum_table_pages_1_based"] = [106]
    with pytest.raises(CourseSourceAuditError, match="invalid curriculum table page"):
        validate_course_source_audit(data)

def test_all_eight_semesters_are_required():
    data = read_manifest()
    data["sources"][0]["semester_coverage"] = [1, 2, 3, 4, 5, 6, 7]
    with pytest.raises(CourseSourceAuditError, match="all eight semesters"):
        validate_course_source_audit(data)

def test_catalogue_source_identity_must_match_manifest():
    data = read_manifest()
    def wrong_source(path):
        item = read_catalogue(path)
        item["source_url"] = "https://cac.annauniv.edu/wrong.pdf"
        return item
    with pytest.raises(CourseSourceAuditError, match="source URL mismatch"):
        validate_course_source_audit(data, wrong_source)

def test_catalogue_page_inventory_must_match_manifest():
    data = read_manifest()
    def wrong_page(path):
        item = read_catalogue(path)
        item["courses"][0]["source_pdf_page"] = 99
        return item
    with pytest.raises(CourseSourceAuditError, match="page inventory mismatch"):
        validate_course_source_audit(data, wrong_page)

def test_sha256_is_not_fabricated():
    data = read_manifest()
    data["sources"][0]["sha256"] = "not-a-digest"
    with pytest.raises(CourseSourceAuditError, match="SHA-256"):
        validate_course_source_audit(data)
