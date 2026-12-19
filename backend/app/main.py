from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from app.core.config import load_registry
from app.services.calculator import calculate_gpa, CalculationError

app = FastAPI(title="Anna University CGPA Calculator API", version="0.2.0")

class Course(BaseModel):
    course_code: str = Field(min_length=1, max_length=32)
    grade: str = Field(min_length=1, max_length=8)
    credits: float = Field(gt=0, le=30)
    exclude_from_gpa: bool = False

class CalculateRequest(BaseModel):
    ruleset_id: str
    courses: list[Course] = Field(min_length=1, max_length=100)

@app.get("/health")
def health():
    return {"status": "ok", "service": "anna-university-cgpa-calculator", "version": "0.2.0"}

@app.get("/api/v1/regulations")
def regulations():
    return load_registry()

@app.post("/api/v1/calculate")
def calculate(payload: CalculateRequest):
    registry = load_registry()
    ruleset = next((r for r in registry["rulesets"] if r["id"] == payload.ruleset_id), None)
    if ruleset is None:
        raise HTTPException(status_code=404, detail="Unknown regulation")
    try:
        gpa = calculate_gpa([c.model_dump() for c in payload.courses], ruleset)
    except CalculationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"ruleset_id": ruleset["id"], "gpa": str(gpa), "verified": True}
