import pytest
from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)
def test_health():
    r=client.get("/health"); assert r.status_code==200 and r.json()["status"]=="ok"
def test_registry_disabled():
    d=client.get("/api/v1/regulations").json(); assert d["rulesets"] and all(not x["enabled"] for x in d["rulesets"])
def test_calculation_blocked():
    r=client.post("/api/v1/calculate",json={"ruleset_id":"AU_R2021_UG","courses":[{"course_code":"MA3151","grade":"O","credits":4,"academic_case":"regular"}]}); assert r.status_code==422

def test_cgpa_calculation_blocked_until_official_gates_are_enabled():
    response=client.post("/api/v1/calculate/cgpa",json={"ruleset_id":"AU_R2021_UG","catalogue_id":"r2021","courses":[{"course_code":"MA3151","grade":"O","credits":4,"semester":1,"academic_case":"regular"}]})
    assert response.status_code==422
    assert "Calculation is locked" in response.json()["detail"]
def test_extract_pdf_text():
    from io import BytesIO
    from reportlab.pdfgen import canvas
    b=BytesIO(); c=canvas.Canvas(b); c.drawString(50,750,"MA3151 Matrices and Calculus A+"); c.save()
    r=client.post("/api/v1/extract",files={"file":("result.pdf",b.getvalue(),"application/pdf")})
    assert r.status_code==200 and "MA3151" in r.json()["raw_text"] and r.json()["review_required"] is True
    assert r.json()["candidate_count"]==1 and r.json()["course_candidates"][0]["grade_candidate"]=="A+"
    assert r.json()["submission_audit"]["missing_course_code_count"]==0
    assert r.json()["submission_audit"]["unresolved_semester_count"]==1
    assert r.json()["submission_audit"]["review_required"] is True
def test_homepage_served():
    r=client.get("/"); assert r.status_code==200 and "CGPA Calculator" in r.text
    assert 'id="printReview"' in r.text and "window.print()" in r.text
    assert 'value="r2017">R2017 · AI &amp; DS</option>' in r.text
    assert 'value="r2021">R2021 · AI &amp; DS</option>' in r.text
    assert 'value="2025-26">R2025 · 2025–26 batch</option>' in r.text
    assert 'value="2026-27-rev1">R2025 Revision 1 · 2026–27</option>' in r.text
    assert "grade_normalization_audit" in r.text
    assert "Normalization audit: raw OCR" in r.text


def test_homepage_requires_regulation_resolution_before_catalogue_lookup():
    response = client.get("/")
    assert response.status_code == 200
    assert 'id="joiningYear"' in response.text
    assert 'id="admissionYear"' in response.text  # hidden API-compatible academic-year field
    assert 'id="institutionType"' in response.text
    assert 'id="resolveRegulation"' in response.text
    assert '/api/v1/resolve-regulation' in response.text
    assert 'id="catalogueVersion" disabled' in response.text
    assert "Choose your joining year." in response.text
    assert "Select joining year to calculate your batch" in response.text
    assert "Upload-set notes:" in response.text
    assert "does not confirm transcript completeness" in response.text
    assert "Exact duplicate rows are removed automatically" in response.text
    import re
    element_ids = re.findall(r'\bid="([^"]+)"', response.text)
    assert len(element_ids) == len(set(element_ids))
    assert "tbody tr[data-filename]" in response.text
    assert 'content:"Course code"' in response.text
def test_client_cannot_submit_calculation_exclusion_flag():
    r=client.post("/api/v1/calculate",json={"ruleset_id":"AU_R2021_UG","courses":[{"course_code":"MA3151","grade":"O","credits":4,"exclude_from_gpa":True,"academic_case":"regular"}]})
    assert r.status_code==422
def test_catalogue_lookup_separates_source_verification_from_calculation_approval():
    r=client.get("/api/v1/catalogue/ai-ds/r2021/MA3151")
    assert r.status_code==200 and r.json()["credits"]=="4"
    assert r.json()["source_verified"] is True and r.json()["verified"] is True
    assert "checked against official" in r.json()["source_verification_status"]
    assert r.json()["calculation_approved"] is False
    assert r.json()["calculation_approval_status"].startswith("not_approved")
    assert r.json()["usable_for_calculation"] is False

def test_catalogue_list_reports_source_verified_but_calculation_disabled():
    response=client.get("/api/v1/catalogues")
    assert response.status_code==200
    assert len(response.json())==4
    assert all(item["source_verified"] is True for item in response.json())
    assert all(item["enabled_for_calculation"] is False for item in response.json())
    assert all(item["calculation_approval_status"].startswith("not_approved") for item in response.json())
def test_batch_extract_multiple_files():
    from io import BytesIO
    from reportlab.pdfgen import canvas
    def make_pdf(text):
        b=BytesIO(); c=canvas.Canvas(b); c.drawString(40,750,text); c.save(); return b.getvalue()
    files=[("files",("sem1.pdf",make_pdf("MA3151 Matrices and Calculus A+"),"application/pdf")),("files",("sem2.pdf",make_pdf("AD3251 Data Structures Design O"),"application/pdf"))]
    r=client.post("/api/v1/extract/batch",files=files)
    assert r.status_code==200 and r.json()["file_count"]==2 and r.json()["candidate_count"]==2
    assert {x["filename"] for x in r.json()["course_candidates"]}=={"sem1.pdf","sem2.pdf"}
    assert r.json()["submission_audit"]["candidate_count"]==2
    assert r.json()["submission_audit"]["unresolved_semester_count"]==2
    assert r.json()["submission_audit"]["review_required"] is True
def test_batch_limit():
    files=[("files",(f"{i}.txt",b"not supported","text/plain")) for i in range(9)]
    r=client.post("/api/v1/extract/batch",files=files)
    assert r.status_code==400 and "at most 8" in r.json()["detail"]

def test_calculation_cannot_be_enabled_by_boolean_alone(monkeypatch):
    import app.main as api
    registry=api.load_registry()
    target=next(x for x in registry["rulesets"] if x["id"]=="AU_R2021_UG")
    target["enabled"]=True
    monkeypatch.setattr(api,"load_registry",lambda:registry)
    r=client.post("/api/v1/calculate",json={"ruleset_id":"AU_R2021_UG","courses":[{"course_code":"MA3151","grade":"O","credits":4,"academic_case":"regular"}]})
    assert r.status_code==422 and "complete programme credit catalogue" in r.json()["detail"]

def test_catalogue_registry_lists_distinct_curriculum_versions():
    r=client.get("/api/v1/catalogues")
    assert r.status_code==200
    ids={x["catalogue_id"] for x in r.json()}
    assert "AU_BTECH_AIDS_R2017_EXTRACTED_DRAFT" in ids
    assert "AU_BTECH_AIDS_R2021_REVISED_CURRENT" in ids
    assert "AU_BTECH_AIDS_R2025_2025_26" in ids
    assert "AU_BTECH_AIDS_R2025_REV1_2026_27" in ids
    assert all(x["enabled_for_calculation"] is False for x in r.json())
def test_r2025_initial_curriculum_course_lookup():
    r=client.get("/api/v1/catalogue/ai-ds/r2025/2025-26/ME25C04")
    assert r.status_code==200 and r.json()["credits"]=="2"
    assert r.json()["source_verified"] is True and r.json()["verified"] is True
    assert r.json()["calculation_approved"] is False
def test_r2025_revision_one_curriculum_course_lookup():
    r=client.get("/api/v1/catalogue/ai-ds/r2025/2026-27-rev1/ME25C16")
    assert r.status_code==200 and r.json()["credits"]=="1"
    assert r.json()["source_verified"] is True and r.json()["verified"] is True
    assert r.json()["calculation_approved"] is False
def test_r2021_full_catalogue_has_all_semesters_and_summary_totals():
    import json
    from decimal import Decimal
    from pathlib import Path
    path=Path(__file__).resolve().parents[1]/"app"/"data"/"ai_ds_r2021_extracted.json"
    data=json.loads(path.read_text())
    assert {x["semester"] for x in data["courses"] if x["semester"]}==set(range(1,9))
    assert data["official_semester_credit_totals"]["7_or_8"]==14
    assert sum(Decimal(c["credits"]) for c in data["courses"] if c.get("semester")==7)==Decimal("14")
    assert sum(Decimal(c["credits"]) for c in data["courses"] if c.get("semester")==8)==Decimal("10")
    assert data["official_semester_credit_totals"]["8_or_7"]==10

def test_r2019_university_department_scope_stays_disabled():
    registry=client.get("/api/v1/regulations").json()
    rules=next(x for x in registry["rulesets"] if x["id"]=="AU_R2019_UD")
    assert rules["enabled"] is False
    assert "University Departments only" in rules["scope"]
    assert rules["grade_points"]["C"]=="5"

def test_r2021_catalogue_semester_credit_totals_reconcile():
    import json
    from decimal import Decimal
    from pathlib import Path
    data=json.loads((Path(__file__).resolve().parents[1]/"app"/"data"/"ai_ds_r2021_extracted.json").read_text())
    for sem in range(1,7):
        total=sum((Decimal(c["credits"]) for c in data["courses"] if c.get("semester")==sem),Decimal("0"))
        assert total==Decimal(str(data["official_semester_credit_totals"][str(sem)])), (sem,total)
    assert all(c["credits"]=="0" for c in data["courses"] if c["kind"]=="ncc_excluded")
def test_r2025_catalogue_semester_totals_reconcile():
    import json
    from decimal import Decimal
    from pathlib import Path
    base=Path(__file__).resolve().parents[1]/"app"/"data"
    for filename in ("ai_ds_r2025_2025_26.json","ai_ds_r2025_rev1_2026_27.json"):
        data=json.loads((base/filename).read_text())
        for sem,total in data["official_semester_credit_totals"].items():
            calculated=sum((Decimal(c["credits"]) for c in data["courses"] if str(c.get("semester"))==sem),Decimal("0"))
            assert calculated==Decimal(str(total)), (filename,sem,calculated,total)

def test_regulation_grade_exclusion_policies_are_distinct():
    registry=client.get("/api/v1/regulations").json()
    rules={x["id"]:x for x in registry["rulesets"]}
    assert rules["AU_R2017_UG"]["calculation_policy"]["excluded_grades"]==["RA"]
    assert rules["AU_R2017_UG"]["calculation_policy"]["result_sheet_only_grades"]==["SA"]
    assert rules["AU_R2017_UG"]["calculation_policy"]["zero_point_grades"]==["W"]
    assert rules["AU_R2021_UG"]["calculation_policy"]["excluded_grades"]==["U"]
    assert rules["AU_R2021_UG"]["calculation_policy"]["result_sheet_only_grades"]==["SA"]
    assert rules["AU_R2021_UG"]["calculation_policy"]["zero_point_grades"]==["WD"]
    assert rules["AU_R2025_UG_AFFILIATED"]["calculation_policy"]["excluded_grades"]==[]
    assert set(rules["AU_R2025_UG_AFFILIATED"]["calculation_policy"]["zero_point_grades"])=={"U","SA","WC"}
    assert all(x.get("calculation_api_ready") is False for x in rules.values())

def test_calculation_requires_explicit_api_readiness_gate(monkeypatch):
    import app.main as api
    registry=api.load_registry()
    target=next(x for x in registry["rulesets"] if x["id"]=="AU_R2021_UG")
    target.update({"enabled":True,"status":"approved_for_calculation","credit_catalogue":"verified","calculation_api_ready":False})
    monkeypatch.setattr(api,"load_registry",lambda:registry)
    r=client.post("/api/v1/calculate",json={"ruleset_id":"AU_R2021_UG","courses":[{"course_code":"MA3151","grade":"O","credits":4,"academic_case":"regular"}]})
    assert r.status_code==422 and "complete programme credit catalogue" in r.json()["detail"]

def test_r2017_ai_ds_catalogue_is_extracted_draft_and_stays_disabled():
    response=client.get("/api/v1/catalogues")
    entry=next(x for x in response.json() if x["catalogue_id"]=="AU_BTECH_AIDS_R2017_EXTRACTED_DRAFT")
    assert entry["enabled_for_calculation"] is False and entry["total_programme_credits"]==183
    lookup=client.get("/api/v1/catalogue/ai-ds/r2017/MA8151")
    assert lookup.status_code==200
    assert lookup.json()["credits"]=="4"
    assert lookup.json()["source_verified"] is True and lookup.json()["verified"] is True
    assert lookup.json()["calculation_approved"] is False
    assert lookup.json()["usable_for_calculation"] is False

def _enable_test_r2021(monkeypatch):
    import app.main as api
    registry=api.load_registry()
    target=next(x for x in registry["rulesets"] if x["id"]=="AU_R2021_UG")
    target.update({"enabled":True,"status":"approved_for_calculation","credit_catalogue":"verified","calculation_api_ready":True})
    catalogue={"ruleset_id":"AU_R2021_UG","enabled_for_calculation":True,"source_url":"https://example.edu/verified-curriculum.pdf","courses":[{"course_code":"CS101","credits":"4","semester":1,"source_section":"Semester I","eligible_for_gpa":True}],"catalogue_id":"r2021"}
    monkeypatch.setattr(api,"load_registry",lambda:registry)
    monkeypatch.setattr(api,"load_catalogue",lambda catalogue_id:catalogue)
    return api

def test_enabled_calculation_still_checks_course_credit_and_semester(monkeypatch):
    _enable_test_r2021(monkeypatch)
    wrong_credit=client.post("/api/v1/calculate",json={"ruleset_id":"AU_R2021_UG","catalogue_id":"r2021","courses":[{"course_code":"CS101","grade":"O","credits":3,"semester":1,"academic_case":"regular"}]})
    assert wrong_credit.status_code==422 and "credits do not match" in str(wrong_credit.json()["detail"])
    wrong_semester=client.post("/api/v1/calculate",json={"ruleset_id":"AU_R2021_UG","catalogue_id":"r2021","courses":[{"course_code":"CS101","grade":"O","credits":4,"semester":2,"academic_case":"regular"}]})
    assert wrong_semester.status_code==422 and "semester does not match" in str(wrong_semester.json()["detail"])

def test_enabled_calculation_rejects_unknown_course(monkeypatch):
    _enable_test_r2021(monkeypatch)
    response=client.post("/api/v1/calculate",json={"ruleset_id":"AU_R2021_UG","catalogue_id":"r2021","courses":[{"course_code":"FAKE999","grade":"O","credits":4,"semester":1,"academic_case":"regular"}]})
    assert response.status_code==422 and "course code not found" in str(response.json()["detail"])

def test_calculation_rejects_non_finite_credit_payloads_safely():
    # Send raw JSON because httpx correctly refuses to serialize non-finite Python floats.
    for token in ("NaN","Infinity","-Infinity"):
        payload=(
            '{"ruleset_id":"AU_R2021_UG","catalogue_id":"r2021",'
            '"courses":[{"course_code":"CS101","grade":"O","credits":'+token+',"academic_case":"regular"}]}'
        ).encode()
        response=client.post("/api/v1/calculate",content=payload,headers={"content-type":"application/json"})
        assert response.status_code==422
        assert "finite" in str(response.json()["detail"])

def test_enabled_calculation_accepts_fully_verified_course(monkeypatch):
    _enable_test_r2021(monkeypatch)
    response=client.post("/api/v1/calculate",json={"ruleset_id":"AU_R2021_UG","catalogue_id":"r2021","courses":[{"course_code":"CS101","grade":"O","credits":4,"semester":1,"academic_case":"regular"}]})
    assert response.status_code==200
    assert response.json()["gpa"]=="10.00"
    assert response.json()["catalogue_id"]=="r2021"


def test_enabled_calculation_requires_explicit_catalogue_version(monkeypatch):
    _enable_test_r2021(monkeypatch)
    response=client.post("/api/v1/calculate",json={"ruleset_id":"AU_R2021_UG","courses":[{"course_code":"CS101","grade":"O","credits":4,"semester":1,"academic_case":"regular"}]})
    assert response.status_code==422
    assert "Select a supported programme catalogue version" in response.json()["detail"]


def test_enabled_calculation_rejects_malformed_catalogue_semester(monkeypatch):
    api=_enable_test_r2021(monkeypatch)
    catalogue={"ruleset_id":"AU_R2021_UG","enabled_for_calculation":True,"source_url":"https://example.edu/verified-curriculum.pdf","catalogue_id":"r2021","courses":[{"course_code":"CS101","credits":"4","semester":"Semester One","source_section":"Semester I","eligible_for_gpa":True}]}
    monkeypatch.setattr(api,"load_catalogue",lambda catalogue_id:catalogue)
    response=client.post("/api/v1/calculate",json={"ruleset_id":"AU_R2021_UG","catalogue_id":"r2021","courses":[{"course_code":"CS101","grade":"O","credits":4,"semester":1,"academic_case":"regular"}]})
    assert response.status_code==422
    assert "invalid semester" in str(response.json()["detail"])

def test_supported_catalogue_rows_have_complete_audit_metadata():
    import json
    from decimal import Decimal
    from pathlib import Path

    base=Path(__file__).resolve().parents[1]/"app"/"data"
    filenames=("ai_ds_r2021_extracted.json","ai_ds_r2025_2025_26.json","ai_ds_r2025_rev1_2026_27.json")
    for filename in filenames:
        data=json.loads((base/filename).read_text())
        assert data["source_url"].startswith("https://")
        assert data["ruleset_id"] in {"AU_R2021_UG","AU_R2025_UG_AFFILIATED"}
        seen=set()
        for course in data["courses"]:
            if course.get("course_code"):
                assert course.get("eligible_for_gpa") in {True,False}, (filename,course)
            elif course.get("kind")=="elective_slot":
                # These are curriculum slots; once a course is registered, its grade
                # contributes under the applicable GPA clause. Missing codes still
                # prevent exact transcript matching until the actual option is known.
                assert course.get("eligible_for_gpa") is True, (filename,course)
            assert course.get("source_section") or course.get("source_clause"), (filename,course)
            assert course.get("source_url") or data.get("source_url"), (filename,course)
            assert isinstance(course.get("source_pdf_page"),int) and course["source_pdf_page"]>0, (filename,course)
            if course.get("semester") is None:
                assert course.get("eligible_semesters"), (filename,course)
                assert all(1<=int(value)<=8 for value in course["eligible_semesters"]), (filename,course)
            else:
                assert 1<=int(course["semester"])<=8, (filename,course)
            credits=Decimal(str(course["credits"]))
            assert credits.is_finite() and Decimal("0")<=credits<=Decimal("30"), (filename,course)
            code=course.get("course_code")
            if code:
                assert code not in seen, (filename,code)
                seen.add(code)

def test_enabled_calculation_rejects_duplicate_course_attempts(monkeypatch):
    _enable_test_r2021(monkeypatch)
    response=client.post("/api/v1/calculate",json={"ruleset_id":"AU_R2021_UG","catalogue_id":"r2021","courses":[{"course_code":"CS101","grade":"U","credits":4,"semester":1,"academic_case":"regular"},{"course_code":"CS101","grade":"O","credits":4,"semester":1,"academic_case":"regular"}]})
    assert response.status_code==422
    assert "duplicate course record" in str(response.json()["detail"])

def test_calculation_blocks_nonstandard_academic_cases(monkeypatch):
    _enable_test_r2021(monkeypatch)
    for case in ("arrear_repeat","revaluation","withdrawal","readmission","skill_replacement","honours_minor","ncc","value_added"):
        response=client.post("/api/v1/calculate",json={"ruleset_id":"AU_R2021_UG","catalogue_id":"r2021","courses":[{"course_code":"CS101","grade":"O","credits":4,"semester":1,"academic_case":case}]})
        assert response.status_code==422, case
        assert response.json()["detail"]["manual_review_required"] is True


def test_end_to_end_synthetic_result_upload_review_lookup_and_calculation_lock():
    from io import BytesIO
    from reportlab.pdfgen import canvas
    stream=BytesIO()
    pdf=canvas.Canvas(stream)
    pdf.drawString(45,750,"SEMESTER I")
    pdf.drawString(45,725,"MA3151 Matrices and Calculus A+ 4")
    pdf.save()
    extracted=client.post("/api/v1/extract",files={"file":("synthetic-result.pdf",stream.getvalue(),"application/pdf")})
    assert extracted.status_code==200
    candidate=extracted.json()["course_candidates"][0]
    assert candidate["course_code_candidate"]=="MA3151"
    assert candidate["grade_candidate"]=="A+"
    assert candidate["semester_candidate"]==1
    lookup=client.get("/api/v1/catalogue/ai-ds/r2021/MA3151")
    assert lookup.status_code==200 and lookup.json()["source_verified"] is True
    assert lookup.json()["calculation_approved"] is False
    calculation=client.post("/api/v1/calculate",json={"ruleset_id":"AU_R2021_UG","catalogue_id":"r2021","courses":[{"course_code":"MA3151","grade":"A+","credits":4,"semester":1,"academic_case":"regular"}]})
    assert calculation.status_code==422
    assert "locked" in calculation.json()["detail"]


def test_supported_catalogues_reconcile_official_semester_credit_totals():
    import json
    from decimal import Decimal
    from pathlib import Path
    base=Path(__file__).resolve().parents[1]/"app"/"data"
    files=("ai_ds_r2021_extracted.json","ai_ds_r2025_2025_26.json","ai_ds_r2025_rev1_2026_27.json")
    for filename in files:
        data=json.loads((base/filename).read_text())
        observed={}
        for course in data["courses"]:
            semester=course.get("semester")
            if semester is not None:
                observed[str(semester)]=observed.get(str(semester),Decimal("0"))+Decimal(str(course["credits"]))
        for key,expected in data["official_semester_credit_totals"].items():
            if key=="7_or_8":
                actual=observed.get("7",Decimal("0"))
            elif key=="8_or_7":
                actual=observed.get("8",Decimal("0"))
            else:
                actual=observed.get(key,Decimal("0"))
            assert actual==Decimal(str(expected)), (filename,key,actual,expected)

def test_academic_case_endpoint_lists_supported_and_blocked_cases():
    response=client.get("/api/v1/academic-cases")
    assert response.status_code==200
    data=response.json()
    assert [row["code"] for row in data["supported"]]==["regular"]
    blocked={row["code"] for row in data["manual_review_required"]}
    assert {"arrear_repeat","revaluation","withdrawal","readmission","skill_replacement","honours_minor","ncc","value_added"}<=blocked

def test_enabled_calculation_rejects_missing_semester(monkeypatch):
    _enable_test_r2021(monkeypatch)
    response=client.post("/api/v1/calculate",json={"ruleset_id":"AU_R2021_UG","catalogue_id":"r2021","courses":[{"course_code":"CS101","grade":"O","credits":4,"academic_case":"regular"}]})
    assert response.status_code==422
    assert "semester is required" in str(response.json()["detail"])

def test_2020_21_non_autonomous_affiliated_cohort_maps_to_r2017_not_new_regulation():
    registry=client.get("/api/v1/regulations").json()
    mapping=next(x for x in registry["rulesets"] if x["id"]=="AU_R2020_UG_UNVERIFIED")
    assert mapping["status"]=="verified_applicability_mapping"
    assert mapping["mapped_ruleset_id"]=="AU_R2017_UG"
    assert mapping["admission_cohort"]=="2020-2021"
    assert mapping["enabled"] is False and mapping["calculation_api_ready"] is False
    assert "not a separate R2020 regulation" in mapping["scope"]
    assert mapping["source"]["url"].endswith("00.%20UG%20%28Aff%29%20Reg%20%282017%29%20-%205.9.18.pdf")
    assert mapping["source"]["clauses"] == ["1"]
    assert any("VC 30.21" in item["clauses"][0] for item in mapping["supporting_sources"])
    assert any("2021-10-01" in item["url"] for item in mapping["supporting_sources"])

def test_resolve_regulation_api_maps_2020_cohort_to_r2017_and_never_enables_calculation():
    response=client.post("/api/v1/resolve-regulation",json={"admission_academic_year":"2020-21","institution_type":"non_autonomous_affiliated"})
    assert response.status_code==200
    data=response.json()
    assert data["supported"] is True
    assert data["ruleset_id"]=="AU_R2017_UG" and data["curriculum_id"]=="r2017"
    assert data["calculation_enabled"] is False


def test_resolve_regulation_api_rejects_autonomous_and_unknown_cohorts():
    autonomous=client.post("/api/v1/resolve-regulation",json={"admission_academic_year":"2025-26","institution_type":"autonomous_affiliated"})
    assert autonomous.status_code==200 and autonomous.json()["supported"] is False
    unknown=client.post("/api/v1/resolve-regulation",json={"admission_academic_year":"2027-28","institution_type":"non_autonomous_affiliated"})
    assert unknown.status_code==200 and unknown.json()["status"]=="cohort_not_verified"

def test_r2017_professional_and_open_elective_lookup():
    pe=client.get("/api/v1/catalogue/ai-ds/r2017/AD8001")
    oe=client.get("/api/v1/catalogue/ai-ds/r2017/OCE551")
    assert pe.status_code==200 and pe.json()["elective_slot"]=="PE-I"
    assert oe.status_code==200 and oe.json()["elective_slot"]=="OE-I"
    assert pe.json()["source_verified"] is True and pe.json()["calculation_approved"] is False
    assert oe.json()["source_verified"] is True and oe.json()["calculation_approved"] is False
    assert pe.json()["usable_for_calculation"] is False
    assert oe.json()["usable_for_calculation"] is False

def test_enabled_calculation_aggregates_verified_courses_across_semesters_by_credits(monkeypatch):
    api=_enable_test_r2021(monkeypatch)
    catalogue={
        "ruleset_id":"AU_R2021_UG",
        "enabled_for_calculation":True,
        "source_url":"https://example.edu/verified-curriculum.pdf",
        "catalogue_id":"r2021",
        "courses":[
            {"course_code":"CS101","credits":"4","semester":1,"source_section":"Semester I","eligible_for_gpa":True},
            {"course_code":"CS102","credits":"2","semester":2,"source_section":"Semester II","eligible_for_gpa":True},
        ],
    }
    monkeypatch.setattr(api,"load_catalogue",lambda catalogue_id:catalogue)
    response=client.post("/api/v1/calculate/cgpa",json={
        "ruleset_id":"AU_R2021_UG",
        "catalogue_id":"r2021",        "courses":[
            {"course_code":"CS101","grade":"O","credits":4,"semester":1,"academic_case":"regular"},
            {"course_code":"CS102","grade":"A","credits":2,"semester":2,"academic_case":"regular"},
        ],
    })
    assert response.status_code==200
    # (10*4 + 8*2) / (4+2) = 9.33; not an unweighted semester mean.
    assert response.json()["cgpa"]=="9.33"
    assert response.json()["semester_count"]==2
    assert response.json()["semesters"]==[1,2]


def test_enabled_gpa_endpoint_rejects_multiple_semesters(monkeypatch):
    _enable_test_r2021(monkeypatch)
    catalogue={
        "ruleset_id":"AU_R2021_UG",
        "enabled_for_calculation":True,
        "source_url":"https://example.edu/verified-curriculum.pdf",
        "catalogue_id":"r2021",
        "courses":[
            {"course_code":"CS101","credits":"4","semester":1,"source_section":"Semester I","eligible_for_gpa":True},
            {"course_code":"CS102","credits":"2","semester":2,"source_section":"Semester II","eligible_for_gpa":True},
        ],
    }
    import app.main as api
    monkeypatch.setattr(api,"load_catalogue",lambda catalogue_id:catalogue)
    response=client.post("/api/v1/calculate",json={
        "ruleset_id":"AU_R2021_UG",
        "catalogue_id":"r2021",
        "courses":[
            {"course_code":"CS101","grade":"O","credits":4,"semester":1,"academic_case":"regular"},
            {"course_code":"CS102","grade":"A","credits":2,"semester":2,"academic_case":"regular"},
        ],
    })
    assert response.status_code==422
    assert "Use /api/v1/calculate/cgpa" in response.json()["detail"]


def test_enabled_calculation_detects_duplicate_codes_after_normalization(monkeypatch):
    _enable_test_r2021(monkeypatch)
    response=client.post("/api/v1/calculate",json={
        "ruleset_id":"AU_R2021_UG",
        "catalogue_id":"r2021",
        "courses":[
            {"course_code":"CS101","grade":"U","credits":4,"semester":1,"academic_case":"regular"},
            {"course_code":" cs101 ","grade":"O","credits":4,"semester":1,"academic_case":"regular"},
        ],
    })
    assert response.status_code==422
    assert "duplicate course record" in str(response.json()["detail"])



def test_api_rejects_boolean_and_string_credits_before_calculation():
    for value in (True, "4"):
        response = client.post(
            "/api/v1/calculate",
            json={
                "ruleset_id": "AU_R2021_UG",
                "catalogue_id": "r2021",
                "courses": [{
                    "course_code": "MA3151",
                    "grade": "O",
                    "credits": value,
                    "semester": 1,
                "academic_case":"regular"}],
            },
        )
        assert response.status_code == 422
        assert "credits must be supplied as a JSON number" in str(response.json()["detail"])

    oversized = client.post(
        "/api/v1/calculate",
        json={
            "ruleset_id": "AU_R2021_UG",
            "catalogue_id": "r2021",
            "courses": [{
                "course_code": "MA3151",
                "grade": "O",
                "credits": 10**1000,
                "semester": 1,
            "academic_case":"regular"}],
        },
    )
    assert oversized.status_code == 422


def test_api_rejects_float_and_string_semester_values_without_coercion():
    for value in (1.0, 1.5, "1", True):
        response = client.post(
            "/api/v1/calculate",
            json={
                "ruleset_id": "AU_R2021_UG",
                "catalogue_id": "r2021",
                "courses": [{
                    "course_code": "MA3151",
                    "grade": "O",
                    "credits": 4,
                    "semester": value,
                "academic_case":"regular"}],
            },
        )
        assert response.status_code == 422


def test_api_rejects_private_calculation_exclusion_flag_from_client():
    response = client.post(
        "/api/v1/calculate",
        json={
            "ruleset_id": "AU_R2021_UG",
            "catalogue_id": "r2021",
            "courses": [{
                "course_code": "MA3151",
                "grade": "O",
                "credits": 4,
                "semester": 1,
                "_exclude_from_gpa": True,
            "academic_case":"regular"}],
        },
    )
    assert response.status_code == 422



def test_regulation_resolver_covers_all_verified_admission_cohorts():
    expected = {
        "2017-18": ("AU_R2017_UG", "r2017"),
        "2018-19": ("AU_R2017_UG", "r2017"),
        "2019-20": ("AU_R2017_UG", "r2017"),
        "2020-21": ("AU_R2017_UG", "r2017"),
        "2021-22": ("AU_R2021_UG", "r2021"),
        "2022-23": ("AU_R2021_UG", "r2021"),
        "2023-24": ("AU_R2021_UG", "r2021"),
        "2024-25": ("AU_R2021_UG", "r2021"),
        "2025-26": ("AU_R2025_UG_AFFILIATED", "r2025_2025_26"),
        "2026-27": ("AU_R2025_UG_AFFILIATED", "r2025_rev1_2026_27"),
    }
    for admission_year, (ruleset_id, curriculum_id) in expected.items():
        response = client.post(
            "/api/v1/resolve-regulation",
            json={
                "admission_academic_year": admission_year,
                "institution_type": "non_autonomous_affiliated",
                "programme": "AI_DS",
            },
        )
        assert response.status_code == 200, admission_year
        data = response.json()
        assert data["supported"] is True, admission_year
        assert (data["ruleset_id"], data["curriculum_id"]) == (ruleset_id, curriculum_id)
        assert data["calculation_enabled"] is False


def test_regulation_resolver_rejects_unverified_programme_and_institution_scope():
    invalid_programme = client.post(
        "/api/v1/resolve-regulation",
        json={
            "admission_academic_year": "2025-26",
            "institution_type": "non_autonomous_affiliated",
            "programme": "CSE",
        },
    )
    assert invalid_programme.status_code == 200
    assert invalid_programme.json()["supported"] is False
    assert invalid_programme.json()["calculation_enabled"] is False

    for institution_type in ("university_department", "autonomous_affiliated", "other"):
        response = client.post(
            "/api/v1/resolve-regulation",
            json={
                "admission_academic_year": "2025-26",
                "institution_type": institution_type,
                "programme": "AI_DS",
            },
        )
        assert response.status_code == 200
        assert response.json()["supported"] is False
        assert response.json()["calculation_enabled"] is False


def test_frontend_requires_joining_year_and_institution_selection():
    html = client.get("/").text
    assert '<select id="joiningYear">' in html
    assert 'id="admissionYear"' in html
    assert 'id="institutionType"' in html
    assert 'Affiliated · Non-Autonomous' in html
    assert "Choose your joining year." in html



@pytest.mark.parametrize("endpoint", ["/api/v1/calculate", "/api/v1/calculate/cgpa"])
def test_enabled_calculation_requires_explicit_regular_first_attempt_confirmation(monkeypatch, endpoint):
    api = _enable_test_r2021(monkeypatch)
    catalogue = {
        "ruleset_id": "AU_R2021_UG",
        "enabled_for_calculation": True,
        "source_url": "https://example.edu/verified-curriculum.pdf",
        "catalogue_id": "r2021",
        "courses": [{
            "course_code": "CS101", "credits": "4", "semester": 1,
            "source_section": "Semester I", "eligible_for_gpa": True,
        }],
    }
    monkeypatch.setattr(api, "load_catalogue", lambda catalogue_id: catalogue)
    response = client.post(endpoint, json={
        "ruleset_id": "AU_R2021_UG",
        "catalogue_id": "r2021",
        "courses": [{
            "course_code": "CS101", "grade": "O", "credits": 4, "semester": 1,
        }],
    })
    assert response.status_code == 422
    assert "academic_case must be explicitly confirmed" in str(response.json()["detail"])



def test_batch_extract_reports_partial_file_failures_without_losing_successful_results():
    from io import BytesIO
    from reportlab.pdfgen import canvas

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.drawString(40, 750, "MA3151 Matrices and Calculus A+")
    pdf.save()
    files = [
        ("files", ("valid.pdf", buffer.getvalue(), "application/pdf")),
        ("files", ("unsupported.txt", b"not a supported result format", "text/plain")),
    ]
    response = client.post("/api/v1/extract/batch", files=files)
    assert response.status_code == 200
    body = response.json()
    assert body["successful_files"] == 1
    assert body["file_count"] == 2
    assert body["candidate_count"] == 1
    assert [item["filename"] for item in body["files"] if item["status"] == "error"] == ["unsupported.txt"]
    assert body["submission_audit"]["review_required"] is True



@pytest.mark.parametrize("catalogue_id", ["r2017", "r2021", "r2025_2025_26", "r2025_rev1_2026_27"])
def test_catalogue_coverage_endpoint_reports_review_only_status(catalogue_id):
    response = client.get(f"/api/v1/catalogues/{catalogue_id}/coverage")
    assert response.status_code == 200
    body = response.json()
    assert body["catalogue_id"]
    assert body["coverage"]["course_rows"] > 0
    assert body["review_required"] is True
    assert body["calculation_enabled"] is False


def test_catalogue_coverage_endpoint_rejects_unknown_catalogue():
    response = client.get("/api/v1/catalogues/not-a-catalogue/coverage")
    assert response.status_code == 404
    assert response.json()["detail"] == "Unknown catalogue version"


@pytest.mark.parametrize("endpoint", ["/api/v1/extract", "/api/v1/extract/batch"])
def test_extraction_responses_are_never_cached(monkeypatch, endpoint):
    import asyncio
    import app.main as api

    async def fake_extract(filename, data):
        return {"course_candidates": [], "raw_text": "synthetic test data"}

    monkeypatch.setattr(api, "_extract_document_bounded", fake_extract)
    if endpoint.endswith("/batch"):
        response = client.post(
            endpoint,
            files=[("files", ("synthetic.pdf", b"synthetic bytes", "application/pdf"))],
        )
    else:
        response = client.post(
            endpoint,
            files={"file": ("synthetic.pdf", b"synthetic bytes", "application/pdf")},
        )

    assert response.status_code == 200
    assert response.headers["cache-control"] == "private, no-store, max-age=0"
    assert response.headers["pragma"] == "no-cache"
    assert response.headers["expires"] == "0"
