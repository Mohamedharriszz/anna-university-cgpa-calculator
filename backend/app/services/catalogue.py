import json
from pathlib import Path
DATA_DIR=Path(__file__).resolve().parents[1]/"data"
CATALOGUE_FILES={"r2017":"ai_ds_r2017_pending.json","r2021":"ai_ds_r2021_extracted.json","r2025_2025_26":"ai_ds_r2025_2025_26.json","r2025_rev1_2026_27":"ai_ds_r2025_rev1_2026_27.json"}
def load_catalogue(catalogue_id:str="r2021")->dict:
    filename=CATALOGUE_FILES.get(catalogue_id)
    if filename is None: raise KeyError(f"Unknown catalogue version: {catalogue_id}")
    return json.loads((DATA_DIR/filename).read_text(encoding="utf-8"))
def list_catalogues()->list[dict]:
    out=[]
    for catalogue_id in CATALOGUE_FILES:
        data=load_catalogue(catalogue_id)
        out.append({k:data.get(k) for k in ("catalogue_id","programme","ruleset_id","curriculum_revision","effective_admission_years","effective_admission_year","effective_academic_year","application_scope","applicability_note","source_verified","source_verification_status","calculation_approval_status","enabled_for_calculation","total_programme_credits","source_url","source_status")})
    return out
def lookup_course(course_code:str,*,include_unverified:bool=True,catalogue_id:str="r2021"):
    data=load_catalogue(catalogue_id)
    if not data.get("source_verified") and not include_unverified: return None
    key=course_code.strip().upper()
    row=next((item for item in data["courses"] if item.get("course_code") and item["course_code"].upper()==key),None)
    if row is None:
        for group in data.get("elective_catalogues",[]):
            option=next((item for item in group.get("options",[]) if item.get("course_code") and item["course_code"].upper()==key),None)
            if option is not None:
                row={
                    **option,
                    "semester":group.get("semester"),
                    "kind":"elective_option",
                    "elective_slot":group.get("slot"),
                    "source_section":group.get("slot"),
                    "source_pdf_page":group.get("source_pdf_page"),
                    "source_url":group.get("source_url") or data["source_url"],
                    "eligible_for_gpa":True,
                }
                break
    if row is None: return None
    source_verified = bool(data.get("source_verified"))
    calculation_approved = bool(data.get("enabled_for_calculation"))
    return {
        **row,
        "catalogue_id": data["catalogue_id"],
        "ruleset_id": data["ruleset_id"],
        "source_url": row.get("source_url") or data["source_url"],
        "source_verified": source_verified,
        "source_verification_status": data.get("source_verification_status"),
        "verified": source_verified,
        "calculation_approved": calculation_approved,
        "calculation_approval_status": data.get("calculation_approval_status"),
        "usable_for_calculation": calculation_approved,
        "institution_offering_verified": row.get("institution_offering_verified") is True,
        "student_registration_verified": row.get("student_registration_verified") is True,
        "institution_validation_required": row.get("kind") == "elective_option",
    }

def catalogue_coverage_report(catalogue_id: str) -> dict:
    """Summarise catalogue coverage without treating it as calculation approval."""
    from decimal import Decimal, InvalidOperation

    data = load_catalogue(catalogue_id)
    rows = data.get("courses", [])
    coded = [row for row in rows if row.get("course_code")]
    code_less = [row for row in rows if not row.get("course_code")]
    by_semester = {}
    for row in rows:
        semester = row.get("semester")
        if semester is None:
            continue
        try:
            semester_number = int(semester)
            credits = Decimal(str(row.get("credits", "0")))
        except (TypeError, ValueError, InvalidOperation):
            continue
        entry = by_semester.setdefault(semester_number, {
            "course_rows": 0, "coded_rows": 0, "code_less_rows": 0,
            "catalogue_credit_total": Decimal("0"),
        })
        entry["course_rows"] += 1
        entry["coded_rows"] += int(bool(row.get("course_code")))
        entry["code_less_rows"] += int(not bool(row.get("course_code")))
        entry["catalogue_credit_total"] += credits

    semester_report = []
    for semester, entry in sorted(by_semester.items()):
        entry["catalogue_credit_total"] = str(entry["catalogue_credit_total"].normalize())
        semester_report.append({"semester": semester, **entry})

    elective_groups = []
    for group in data.get("elective_catalogues", []):
        options = group.get("options", [])
        elective_groups.append({
            "slot": group.get("slot"),
            "stream": group.get("stream"),
            "semester": group.get("semester"),
            "option_count": len(options),
            "unique_course_codes": len({
                str(item.get("course_code", "")).strip().upper()
                for item in options if item.get("course_code")
            }),
            "source_pdf_page": group.get("source_pdf_page"),
        })

    provenance_missing = sum(
        1 for row in rows
        if not (row.get("source_url") or data.get("source_url"))
        or not row.get("source_section")
        or not isinstance(row.get("source_pdf_page"), int)
    )
    elective_provenance_missing = sum(
        1 for group in data.get("elective_catalogues", [])
        if not (group.get("source_url") or data.get("source_url"))
        or not isinstance(group.get("source_pdf_page"), int)
    )
    additional_provenance_missing = sum(
        1 for group in additional_groups
        if not group.get("source_url") or not group.get("source_section")
        or not isinstance(group.get("source_pdf_page"), int)
    )
    additional_groups = data.get("additional_course_catalogues", [])
    additional_option_rows = sum(
        len(alternative.get("courses", []))
        for group in additional_groups
        for alternative in group.get("alternatives", [])
    )
    return {
        "catalogue_id": data.get("catalogue_id"),
        "programme": data.get("programme"),
        "ruleset_id": data.get("ruleset_id"),
        "curriculum_revision": data.get("curriculum_revision"),
        "source_verified": bool(data.get("source_verified")),
        "source_verification_status": data.get("source_verification_status"),
        "calculation_approval_status": data.get("calculation_approval_status"),
        "calculation_enabled": bool(data.get("enabled_for_calculation")),
        "coverage": {
            "course_rows": len(rows),
            "coded_rows": len(coded),
            "code_less_rows": len(code_less),
            "unique_fixed_course_codes": len({
                str(row["course_code"]).strip().upper() for row in coded
            }),
            "rows_missing_source_provenance": provenance_missing,
            "by_semester": semester_report,
            "elective_groups": elective_groups,
            "additional_course_groups": len(additional_groups),
            "additional_course_option_rows": additional_option_rows,
            "elective_groups_missing_source_provenance": elective_provenance_missing,
            "additional_groups_missing_source_provenance": additional_provenance_missing,
            "official_semester_credit_totals": data.get("official_semester_credit_totals", {}),
            "programme_credit_total": data.get("total_programme_credits"),
        },
        "limitations": [
            "Code-less rows are curriculum slots or title-only entries, not exact course-code matches.",
            "Elective option lists do not prove that a particular college offered or that a student registered an option.",
            "Conditional Honours/Minor additional-course slots are outside the base programme total and require exact transcript-code and successful-completion evidence.",
            "R2025 Revision 1 transition applicability for continuing cohorts requires University/college confirmation.",
            "Coverage and source transcription checks do not approve official GPA or CGPA calculation.",
        ],
        "review_required": True,
    }
