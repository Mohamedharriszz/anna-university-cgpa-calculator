from dataclasses import dataclass
@dataclass(frozen=True)
class VerificationResult:
    valid: bool
    errors: tuple[str,...]
    warnings: tuple[str,...]
def verify_course(record: dict, catalogue: dict, ruleset: dict) -> VerificationResult:
    errors=[]; warnings=[]; code=str(record.get("course_code", "")).strip().upper(); entry=catalogue.get(code)
    if not entry: errors.append("course code not found in verified catalogue")
    else:
        if record.get("credits") is not None and str(record["credits"])!=str(entry["credits"]): errors.append("supplied credits do not match verified catalogue")
        if entry.get("ruleset_id")!=ruleset.get("id"): errors.append("course catalogue entry belongs to a different ruleset")
        if not entry.get("source_url") or not entry.get("source_clause"): errors.append("course credit provenance is incomplete")
    if str(record.get("grade", "")).strip().upper() not in (ruleset.get("grade_points") or {}): errors.append("grade is not defined by the selected verified ruleset")
    if not ruleset.get("enabled"): errors.append("selected ruleset is disabled pending official verification")
    return VerificationResult(not errors,tuple(errors),tuple(warnings))
