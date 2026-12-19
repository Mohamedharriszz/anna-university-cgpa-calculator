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
    }
