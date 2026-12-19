from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
@dataclass(frozen=True)
class VerificationResult:
    valid: bool
    errors: tuple[str,...]
    warnings: tuple[str,...]
def _same_credit(left,right):
    try: return Decimal(str(left))==Decimal(str(right))
    except (InvalidOperation,TypeError,ValueError): return False
def verify_course(record:dict,catalogue:dict,ruleset:dict)->VerificationResult:
    errors=[]; warnings=[]; code=str(record.get("course_code","")).strip().upper()
    if isinstance(catalogue.get("courses"),list):
        entry=next((r for r in catalogue["courses"] if str(r.get("course_code") or "").upper()==code),None)
        source_url=catalogue.get("source_url"); source_section=entry.get("source_section") if entry else None; cat_ruleset=catalogue.get("ruleset_id")
    else:
        entry=catalogue.get(code); source_url=entry.get("source_url") if entry else None; source_section=entry.get("source_section") or entry.get("source_clause") if entry else None; cat_ruleset=entry.get("ruleset_id") if entry else None
    if not entry: errors.append("course code not found in catalogue")
    else:
        if record.get("credits") is not None and not _same_credit(record["credits"],entry.get("credits")): errors.append("supplied credits do not match catalogue")
        if cat_ruleset!=ruleset.get("id"): errors.append("course catalogue belongs to a different ruleset")
        if not source_url or not source_section: errors.append("course credit provenance is incomplete")
        if entry.get("eligible_for_gpa") is False: errors.append("course is excluded from GPA/CGPA by the programme curriculum")
        if entry.get("eligible_for_gpa") is None: warnings.append("course is an elective slot or has no confirmed GPA eligibility")
        semester=record.get("semester")
        if entry.get("semester") is not None and semester is not None and int(entry["semester"])!=int(semester): errors.append("semester does not match the selected curriculum")
        eligible=entry.get("eligible_semesters")
        if eligible and semester is not None and int(semester) not in [int(x) for x in eligible]: errors.append("course is not listed for the supplied semester")
        if catalogue.get("enabled_for_calculation") is False: warnings.append("catalogue is extracted but not approved for official calculations")
    if str(record.get("grade","")).strip().upper() not in (ruleset.get("grade_points") or {}): errors.append("grade is not defined by the selected ruleset")
    if not ruleset.get("enabled"): errors.append("selected ruleset is disabled pending official verification")
    return VerificationResult(not errors,tuple(errors),tuple(warnings))
