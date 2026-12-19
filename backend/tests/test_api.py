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
