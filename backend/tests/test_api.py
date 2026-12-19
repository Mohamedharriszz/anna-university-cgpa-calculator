from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)
def test_health():
    r=client.get("/health"); assert r.status_code==200 and r.json()["status"]=="ok"
def test_registry_disabled():
    d=client.get("/api/v1/regulations").json(); assert d["rulesets"] and all(not x["enabled"] for x in d["rulesets"])
def test_calculation_blocked():
    r=client.post("/api/v1/calculate",json={"ruleset_id":"AU_R2021_UG","courses":[{"course_code":"MA3151","grade":"O","credits":4}]}); assert r.status_code==422
def test_extract_pdf_text():
    from io import BytesIO
    from reportlab.pdfgen import canvas
    b=BytesIO(); c=canvas.Canvas(b); c.drawString(50,750,"MA3151 Matrices and Calculus A+"); c.save()
    r=client.post("/api/v1/extract",files={"file":("result.pdf",b.getvalue(),"application/pdf")})
    assert r.status_code==200 and "MA3151" in r.json()["raw_text"] and r.json()["review_required"] is True
    assert r.json()["candidate_count"]==1 and r.json()["course_candidates"][0]["grade_candidate"]=="A+"
def test_homepage_served():
    r=client.get("/"); assert r.status_code==200 and "CGPA Calculator" in r.text
def test_client_cannot_submit_calculation_exclusion_flag():
    r=client.post("/api/v1/calculate",json={"ruleset_id":"AU_R2021_UG","courses":[{"course_code":"MA3151","grade":"O","credits":4,"exclude_from_gpa":True}]})
    assert r.status_code==422
def test_catalogue_lookup_discloses_unverified_status():
    r=client.get("/api/v1/catalogue/ai-ds/r2021/MA3151")
    assert r.status_code==200 and r.json()["credits"]=="4"
    assert r.json()["verified"] is False and r.json()["usable_for_calculation"] is False
def test_batch_extract_multiple_files():
    from io import BytesIO
    from reportlab.pdfgen import canvas
    def make_pdf(text):
        b=BytesIO(); c=canvas.Canvas(b); c.drawString(40,750,text); c.save(); return b.getvalue()
    files=[("files",("sem1.pdf",make_pdf("MA3151 Matrices and Calculus A+"),"application/pdf")),("files",("sem2.pdf",make_pdf("AD3251 Data Structures Design O"),"application/pdf"))]
    r=client.post("/api/v1/extract/batch",files=files)
    assert r.status_code==200 and r.json()["file_count"]==2 and r.json()["candidate_count"]==2
    assert {x["filename"] for x in r.json()["course_candidates"]}=={"sem1.pdf","sem2.pdf"}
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
    r=client.post("/api/v1/calculate",json={"ruleset_id":"AU_R2021_UG","courses":[{"course_code":"MA3151","grade":"O","credits":4}]})
    assert r.status_code==422 and "complete programme credit catalogue" in r.json()["detail"]
