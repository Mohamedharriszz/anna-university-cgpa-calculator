from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)
def test_health():
 r=client.get('/health'); assert r.status_code==200 and r.json()['status']=='ok'
def test_registry_disabled():
 d=client.get('/api/v1/regulations').json(); assert d['rulesets'] and all(not x['enabled'] for x in d['rulesets'])
def test_calculation_blocked():
 r=client.post('/api/v1/calculate',json={'ruleset_id':'AU_R2021_UG','courses':[{'course_code':'MA3151','grade':'O','credits':4}]}); assert r.status_code==422
