from pathlib import Path
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, ConfigDict
from app.core.config import load_registry
from app.services.calculator import calculate_gpa, CalculationError
from app.services.document_extractor import extract_document
from app.services.catalogue import lookup_course
app=FastAPI(title='Anna University CGPA Calculator API',version='0.5.0')
FRONTEND_FILE=Path(__file__).resolve().parents[2]/'frontend'/'index.html'
@app.get('/',include_in_schema=False)
def home(): return FileResponse(FRONTEND_FILE)
class Course(BaseModel):
 model_config=ConfigDict(extra='forbid')
 course_code:str=Field(min_length=1,max_length=32)
 grade:str=Field(min_length=1,max_length=8)
 credits:float=Field(gt=0,le=30)
class CalculateRequest(BaseModel):
 ruleset_id:str
 courses:list[Course]=Field(min_length=1,max_length=100)
@app.get('/health')
def health(): return {'status':'ok','service':'anna-university-cgpa-calculator','version':'0.5.0'}
@app.get('/api/v1/regulations')
def regulations(): return load_registry()
@app.post('/api/v1/calculate')
def calculate(payload:CalculateRequest):
 registry=load_registry(); ruleset=next((r for r in registry['rulesets'] if r['id']==payload.ruleset_id),None)
 if ruleset is None: raise HTTPException(status_code=404,detail='Unknown regulation')
 try: gpa=calculate_gpa([c.model_dump() for c in payload.courses],ruleset)
 except CalculationError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc
 return {'ruleset_id':ruleset['id'],'gpa':str(gpa),'verified':True}
@app.post('/api/v1/extract')
async def extract(file:UploadFile=File(...)):
 try: result=extract_document(file.filename or 'upload',await file.read(12*1024*1024+1))
 except ValueError as exc: raise HTTPException(status_code=400,detail=str(exc)) from exc
 except RuntimeError as exc: raise HTTPException(status_code=503,detail=str(exc)) from exc
 return result
@app.get('/api/v1/catalogue/ai-ds/r2021/{course_code}')
def course_lookup(course_code:str):
 course=lookup_course(course_code,include_unverified=True)
 if course is None: raise HTTPException(status_code=404,detail='Course code not found in extracted AI & DS R2021 catalogue')
 return course
