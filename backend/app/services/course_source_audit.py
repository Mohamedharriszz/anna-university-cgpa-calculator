"""Fail-closed validation for Stage 4 official CAC course-source provenance."""
from urllib.parse import urlparse

class CourseSourceAuditError(ValueError):
    """Invalid official source or catalogue provenance."""

def validate_course_source_audit(manifest, catalogue_loader=None):
    def require(ok, message):
        if not ok:
            raise CourseSourceAuditError(message)
    require(isinstance(manifest, dict) and manifest.get("schema_version") == "1.0.0", "unsupported manifest schema")
    scope = manifest.get("scope", {})
    require(scope.get("institution_scope") == "affiliated_non_autonomous", "unsupported institution scope")
    require(scope.get("degree") == "B.Tech." and scope.get("programme_code") == "AI_DS", "Stage 4 audit scope mismatch")
    require(scope.get("calculation_enabled") is False, "source audit cannot enable calculation")
    sources = manifest.get("sources")
    require(isinstance(sources, list) and len(sources) == 4, "four immutable AI&DS curriculum sources are required")
    ids, urls, total, loaded = set(), set(), 0, 0
    expected = set(range(1, 9))
    for source in sources:
        cid = source.get("catalogue_id")
        require(isinstance(cid, str) and cid and cid not in ids, "catalogue IDs must be unique")
        ids.add(cid)
        url = source.get("source_url", "")
        parsed = urlparse(url)
        require(parsed.scheme == "https" and parsed.netloc == "cac.annauniv.edu" and parsed.path.lower().endswith(".pdf"), f"{cid}: official CAC PDF URL required")
        require(url not in urls, f"{cid}: duplicate source URL")
        urls.add(url)
        pages = source.get("pdf_page_count")
        require(isinstance(pages, int) and not isinstance(pages, bool) and pages > 0, f"{cid}: positive PDF page count required")
        table_pages = source.get("curriculum_table_pages_1_based")
        require(isinstance(table_pages, list) and table_pages and all(isinstance(p, int) and 1 <= p <= pages for p in table_pages), f"{cid}: invalid curriculum table page evidence")
        require(set(source.get("semester_coverage", [])) == expected, f"{cid}: all eight semesters must be explicitly covered")
        require(source.get("source_access") == "opened_and_page_count_verified", f"{cid}: source must be directly accessed")
        require(bool(source.get("transcription_status")), f"{cid}: transcription status required")
        count = source.get("catalogue_course_rows")
        require(isinstance(count, int) and count > 0, f"{cid}: catalogue row count required")
        page_values = source.get("catalogue_page_values_1_based")
        require(isinstance(page_values, list) and page_values and all(isinstance(p, int) and 1 <= p <= pages for p in page_values), f"{cid}: catalogue row page values outside source PDF")
        digest = source.get("sha256")
        require(digest is None or (isinstance(digest, str) and len(digest) == 64 and all(c in "0123456789abcdefABCDEF" for c in digest)), f"{cid}: SHA-256 must be null or 64 hex characters")
        require(isinstance(source.get("unresolved"), list), f"{cid}: unresolved issues must be explicit")
        if catalogue_loader:
            catalogue = catalogue_loader(source["catalogue_path"])
            require(catalogue.get("catalogue_id") == cid, f"{cid}: catalogue ID mismatch")
            require(catalogue.get("source_url") == url, f"{cid}: catalogue source URL mismatch")
            rows = catalogue.get("courses", [])
            require(len(rows) == count, f"{cid}: course row count mismatch")
            require({r.get("semester") for r in rows if r.get("semester") is not None} == expected, f"{cid}: catalogue semester coverage mismatch")
            actual_pages = sorted({r.get("source_pdf_page") for r in rows if r.get("source_pdf_page") is not None})
            require(actual_pages == sorted(page_values), f"{cid}: catalogue source page inventory mismatch")
            require(catalogue.get("enabled_for_calculation") is False, f"{cid}: catalogue calculation must remain disabled")
            loaded += 1
        total += count
    summary = manifest.get("coverage_summary", {})
    require(summary.get("catalogues_audited") == 4 and summary.get("official_pdf_sources_opened") == 4, "source audit summary mismatch")
    require(summary.get("course_rows_in_existing_catalogues") == total, "course row summary mismatch")
    require(summary.get("calculation_enabled_catalogues") == 0, "calculation enablement summary must remain zero")
    return {"catalogues_audited": 4, "catalogues_loaded": loaded, "course_rows": total}
