from pathlib import Path
import asyncio
import logging
import math
import threading
import time
from fastapi import FastAPI, HTTPException, UploadFile, File, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import Literal
from app.core.config import load_registry
from app.services.calculator import calculate_gpa, calculate_cgpa, CalculationError
from app.services.document_extractor import extract_document, MAX_UPLOAD_BYTES
from app.services.catalogue import lookup_course, list_catalogues, load_catalogue, catalogue_coverage_report
from app.services.verifier import verify_course
from app.services.submission_audit import audit_submission
from app.services.special_cases import validate_academic_case, MANUAL_REVIEW_CASES
from app.services.regulation_resolver import resolve_affiliated_cohort
from app.services.academic_path_resolver import resolve_academic_path
logger = logging.getLogger(__name__)
app=FastAPI(title="Anna University CGPA Calculator API",version="0.6.0")
MAX_REQUEST_BODY_BYTES = 50 * 1024 * 1024
# Per-process OCR admission control. OCR runs off the event loop and at most two
# documents are processed concurrently per worker process.
OCR_MAX_CONCURRENT_DOCUMENTS = 2
_ocr_semaphore = threading.BoundedSemaphore(OCR_MAX_CONCURRENT_DOCUMENTS)


def _extract_document_sync(filename: str, data: bytes):
    with _ocr_semaphore:
        return extract_document(filename, data)


async def _extract_document_bounded(filename: str, data: bytes):
    return await run_in_threadpool(_extract_document_sync, filename, data)



class RequestBodyTooLarge(Exception):
    pass


class RequestBodyLimitMiddleware:
    """Bound request bytes even when clients omit Content-Length or stream chunked bodies."""

    def __init__(self, application, max_bytes: int):
        self.application = application
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope.get("method") not in {"POST", "PUT", "PATCH"}:
            await self.application(scope, receive, send)
            return

        headers = {key.lower(): value for key, value in scope.get("headers", [])}
        raw_length = headers.get(b"content-length")
        if raw_length is not None:
            try:
                declared_length = int(raw_length)
            except (TypeError, ValueError):
                await self._reject(send, 400, "Invalid Content-Length header")
                return
            if declared_length < 0:
                await self._reject(send, 400, "Invalid Content-Length header")
                return
            if declared_length > self.max_bytes:
                await self._reject(send, 413, "Request body exceeds the 50 MB API limit")
                return

        received = 0

        async def limited_receive():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    raise RequestBodyTooLarge
            return message

        try:
            await self.application(scope, limited_receive, send)
        except RequestBodyTooLarge:
            await self._reject(send, 413, "Request body exceeds the 50 MB API limit")

    @staticmethod
    async def _reject(send, status_code: int, detail: str):
        body = ('{"detail":"' + detail + '"}').encode("utf-8")
        await send({"type": "http.response.start", "status": status_code, "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]})
        await send({"type": "http.response.body", "body": body})


app.add_middleware(RequestBodyLimitMiddleware, max_bytes=MAX_REQUEST_BODY_BYTES)


@app.middleware("http")
async def prevent_ocr_response_caching(request: Request, call_next):
    """Keep extracted academic records out of browser and intermediary caches."""
    response = await call_next(request)
    if request.url.path in {"/api/v1/extract", "/api/v1/extract/batch"}:
        response.headers["Cache-Control"] = "private, no-store, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response


def _json_safe_validation_value(value):
    if isinstance(value, BaseException):
        return str(value)
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if isinstance(value, dict):
        return {str(key): _json_safe_validation_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe_validation_value(item) for item in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"detail": _json_safe_validation_value(exc.errors())},
    )
FRONTEND_FILE=Path(__file__).resolve().parents[2]/"frontend"/"index.html"
@app.get("/",include_in_schema=False)
def home(): return FileResponse(FRONTEND_FILE)
class Course(BaseModel):
    model_config=ConfigDict(extra="forbid")
    course_code:str=Field(min_length=1,max_length=32)
    grade:str=Field(min_length=1,max_length=8)
    credits:float=Field(gt=0,le=30,allow_inf_nan=False)
    semester:int|None=Field(default=None,ge=1,le=8,strict=True)
    academic_case:Literal["regular","arrear_repeat","revaluation","withdrawal","readmission","skill_replacement","honours_minor","ncc","value_added","off_campus_transfer","dropped_course","additional_course_substitution"]|None=None

    @field_validator("course_code")
    @classmethod
    def normalise_course_code(cls, value):
        normalised = value.strip().upper()
        if not normalised:
            raise ValueError("course_code must not be blank")
        return normalised

    @field_validator("grade")
    @classmethod
    def normalise_grade(cls, value):
        normalised = value.strip().upper()
        if not normalised:
            raise ValueError("grade must not be blank")
        return normalised

    @field_validator("credits", mode="before")
    @classmethod
    def reject_boolean_or_string_credits(cls, value):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("credits must be supplied as a JSON number")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("credits must be finite")
        return value
class ResolveRegulationRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
    admission_academic_year:str=Field(min_length=7,max_length=7,pattern=r"^20[0-9]{2}-[0-9]{2}$")
    institution_type:str=Field(min_length=1,max_length=64)
    programme:str=Field(default="AI_DS",min_length=1,max_length=64)

class ResolveAcademicPathRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
    institution_type:str=Field(min_length=1,max_length=64)
    study_mode:str=Field(min_length=1,max_length=32)
    degree:str=Field(min_length=2,max_length=16)
    programme_code:str=Field(min_length=1,max_length=64)
    department_code:str=Field(min_length=1,max_length=64)
    admission_academic_year:str=Field(min_length=7,max_length=7)
    current_academic_year:str|None=Field(default=None,min_length=7,max_length=7)
    is_readmitted:bool=False
    rejoining_academic_year:str|None=Field(default=None,min_length=7,max_length=7)

class CalculateRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
    ruleset_id:str=Field(min_length=1,max_length=100)
    catalogue_id:str|None=Field(default=None,min_length=1,max_length=100)
    courses:list[Course]=Field(min_length=1,max_length=100)
@app.get("/health")
def health(): return {"status":"ok","service":"anna-university-cgpa-calculator","version":"0.6.0"}
@app.get("/api/v1/regulations")
def regulations(): return load_registry()
@app.post("/api/v1/resolve-regulation")
def resolve_regulation(payload: ResolveRegulationRequest):
    result = resolve_affiliated_cohort(
        payload.admission_academic_year,
        payload.institution_type,
        payload.programme,
    )
    return {
        "supported": result.supported,
        "ruleset_id": result.ruleset_id,
        "curriculum_id": result.curriculum_id,
        "status": result.status,
        "reason": result.reason,
        "calculation_enabled": False,
    }


@app.post("/api/v2/resolve-academic-path")
def resolve_academic_path_v2(payload: ResolveAcademicPathRequest):
    result = resolve_academic_path(
        institution_type=payload.institution_type,
        study_mode=payload.study_mode,
        degree=payload.degree,
        programme_code=payload.programme_code,
        department_code=payload.department_code,
        admission_academic_year=payload.admission_academic_year,
        current_academic_year=payload.current_academic_year,
        is_readmitted=payload.is_readmitted,
        rejoining_academic_year=payload.rejoining_academic_year,
    )
    return result.to_dict()


@app.get("/api/v1/academic-cases")
def academic_cases():
    return {
        "supported": [{"code": "regular", "label": "Regular first attempt"}],
        "manual_review_required": [
            {"code": code, "reason": reason}
            for code, reason in MANUAL_REVIEW_CASES.items()
        ],
        "warning": "Unsupported cases are blocked from calculation until regulation-specific handling is verified.",
    }


def _verify_calculation_payload(payload: CalculateRequest):
    registry = load_registry()
    ruleset = next((item for item in registry["rulesets"] if item["id"] == payload.ruleset_id), None)
    if ruleset is None:
        raise HTTPException(status_code=404, detail="Unknown regulation")
    if (
        not ruleset.get("enabled")
        or ruleset.get("status") != "approved_for_calculation"
        or ruleset.get("credit_catalogue") != "verified"
        or ruleset.get("calculation_api_ready") is not True
    ):
        raise HTTPException(
            status_code=422,
            detail="Calculation is locked: regulation and complete programme credit catalogue have not passed verification",
        )

    catalogue_ids = {
        "AU_R2017_UG": {"r2017"},
        "AU_R2021_UG": {"r2021"},
        "AU_R2025_UG_AFFILIATED": {"r2025_2025_26", "r2025_rev1_2026_27"},
    }
    catalogue_id = payload.catalogue_id
    if catalogue_id not in catalogue_ids.get(ruleset["id"], set()):
        raise HTTPException(
            status_code=422,
            detail="Select a supported programme catalogue version for the chosen regulation",
        )
    catalogue = load_catalogue(catalogue_id)
    if catalogue.get("ruleset_id") != ruleset["id"] or catalogue.get("enabled_for_calculation") is not True:
        raise HTTPException(status_code=422, detail="Programme catalogue is not approved for this regulation")

    verified_courses = []
    seen_course_codes = set()
    for course in payload.courses:
        record = course.model_dump()
        if record.get("academic_case") is None:
            raise HTTPException(
                status_code=422,
                detail={
                    "course_code": record["course_code"],
                    "errors": ["academic_case must be explicitly confirmed as regular first attempt; no default is assumed"],
                    "manual_review_required": True,
                },
            )
        case_result = validate_academic_case(record.get("academic_case"))
        if not case_result.accepted:
            raise HTTPException(
                status_code=422,
                detail={
                    "course_code": record["course_code"],
                    "academic_case": case_result.code,
                    "errors": [case_result.message],
                    "manual_review_required": True,
                },
            )
        normalized_code = record["course_code"].strip().upper()
        if normalized_code in seen_course_codes:
            raise HTTPException(
                status_code=422,
                detail={
                    "course_code": normalized_code,
                    "errors": ["duplicate course record; repeat-attempt resolution is not enabled for this regulation"],
                    "warnings": [],
                },
            )
        seen_course_codes.add(normalized_code)
        result = verify_course(record, catalogue, ruleset)
        if not result.valid or result.warnings:
            raise HTTPException(
                status_code=422,
                detail={
                    "course_code": record["course_code"],
                    "errors": list(result.errors),
                    "warnings": list(result.warnings),
                },
            )
        verified_courses.append(record)
    return ruleset, catalogue, verified_courses


@app.post("/api/v1/calculate")
def calculate(payload: CalculateRequest):
    ruleset, catalogue, verified_courses = _verify_calculation_payload(payload)
    semesters = {course["semester"] for course in verified_courses}
    if len(semesters) != 1:
        raise HTTPException(
            status_code=422,
            detail="Multiple semesters detected. Use /api/v1/calculate/cgpa for cumulative calculation.",
        )
    try:
        gpa = calculate_gpa(verified_courses, ruleset)
    except CalculationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "ruleset_id": ruleset["id"],
        "catalogue_id": catalogue["catalogue_id"],
        "semester": next(iter(semesters)),
        "gpa": str(gpa),
        "verified": True,
        "verification": {
            "regulation": "approved",
            "catalogue": "approved",
            "submitted_courses": "matched",
        },
    }


@app.post("/api/v1/calculate/cgpa")
def calculate_cumulative(payload: CalculateRequest):
    ruleset, catalogue, verified_courses = _verify_calculation_payload(payload)
    semester_groups = {}
    for course in verified_courses:
        semester_groups.setdefault(course["semester"], []).append(course)
    try:
        cgpa = calculate_cgpa(semester_groups.values(), ruleset)
    except CalculationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "ruleset_id": ruleset["id"],
        "catalogue_id": catalogue["catalogue_id"],
        "cgpa": str(cgpa),
        "semester_count": len(semester_groups),
        "semesters": sorted(semester_groups),
        "course_count": len(verified_courses),
        "verified": True,
        "verification": {
            "regulation": "approved",
            "catalogue": "approved",
            "submitted_courses": "matched",
        },
    }


@app.post("/api/v1/extract")
async def extract(file:UploadFile=File(...)):
    filename=file.filename or "upload"
    try:
        data=await file.read(MAX_UPLOAD_BYTES+1)
        result=await _extract_document_bounded(filename,data)
    except ValueError as exc:
        raise HTTPException(status_code=400,detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503,detail=str(exc)) from exc
    finally:
        await file.close()
    result["submission_audit"] = audit_submission(result.get("course_candidates", []))
    return result


@app.post("/api/v1/extract/batch")
async def extract_batch(files:list[UploadFile]=File(...)):
    if not files:
        raise HTTPException(status_code=400,detail="Select at least one result file")
    if len(files)>8:
        raise HTTPException(status_code=400,detail="A batch can contain at most 8 files")

    total_bytes=0
    payloads=[]
    try:
        # Read and validate the bounded batch before starting OCR. This keeps the
        # aggregate-size guard deterministic and lets the two-worker OCR limiter
        # process independent files concurrently without unbounded task creation.
        for upload in files:
            filename=upload.filename or "upload"
            data=await upload.read(MAX_UPLOAD_BYTES+1)
            total_bytes+=len(data)
            if len(data)>MAX_UPLOAD_BYTES:
                raise HTTPException(status_code=413,detail=f"{filename} exceeds the 12 MB per-file limit")
            if total_bytes>48*1024*1024:
                raise HTTPException(status_code=413,detail="Combined batch exceeds 48 MB")
            payloads.append((filename,data))
    finally:
        for upload in files:
            await upload.close()

    async def process_one(filename: str, data: bytes):
        started=time.perf_counter()
        try:
            result=await _extract_document_bounded(filename,data)
            result["processing_ms"]=round((time.perf_counter()-started)*1000)
            return {"filename":filename,"status":"extracted","result":result,"processing_ms":result["processing_ms"]}
        except (ValueError,RuntimeError) as exc:
            return {"filename":filename,"status":"error","error":str(exc)}
        except Exception as exc:
            # Keep one unexpected OCR failure from turning the whole batch into
            # an HTML 500 page. Log only the exception class, never user data.
            logger.error("Unexpected OCR failure (type=%s)", type(exc).__name__)
            return {"filename":filename,"status":"error","error":"Unexpected extraction error. Check the image/PDF and retry this file."}

    # _ocr_semaphore caps actual OCR work at two documents per worker process.
    # gather preserves input order while allowing the CPU-bound work to overlap.
    results=await asyncio.gather(*(process_one(filename,data) for filename,data in payloads))
    all_candidates=[]
    for item in results:
        if item["status"]=="extracted":
            filename=item["filename"]
            for candidate in item["result"].get("course_candidates",[]):
                candidate["filename"]=filename
                all_candidates.append(candidate)

    return {
        "file_count":len(files),
        "successful_files":sum(item["status"]=="extracted" for item in results),
        "candidate_count":len(all_candidates),
        "review_required":True,
        "files":results,
        "course_candidates":all_candidates,
        "submission_audit":audit_submission(all_candidates),
        "warning":"Batch extraction is not academic verification. Review each field and confirm the regulation and credit catalogue.",
    }
@app.get("/api/v1/catalogues")
def catalogues(): return list_catalogues()
@app.get("/api/v1/catalogues/{catalogue_id}/coverage")
def catalogue_coverage(catalogue_id: str):
    # Public catalogue IDs are stable, descriptive IDs returned by
    # GET /api/v1/catalogues. The coverage service uses internal file keys.
    catalogue_keys = {
        "AU_BTECH_AIDS_R2017_EXTRACTED_DRAFT": "r2017",
        "AU_BTECH_AIDS_R2021_REVISED_CURRENT": "r2021",
        "AU_BTECH_AIDS_R2025_2025_26": "r2025_2025_26",
        "AU_BTECH_AIDS_R2025_REV1_2026_27": "r2025_rev1_2026_27",
    }
    internal_id = catalogue_keys.get(catalogue_id, catalogue_id)
    try:
        return catalogue_coverage_report(internal_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Unknown catalogue version") from exc
@app.get("/api/v1/catalogue/ai-ds/r2017/{course_code}")
def course_lookup_r2017(course_code:str):
    course=lookup_course(course_code,include_unverified=True,catalogue_id="r2017")
    if course is None: raise HTTPException(status_code=404,detail="R2017 AI & DS catalogue is an unverified draft; do not use it for official calculation")
    return course
@app.get("/api/v1/catalogue/ai-ds/r2021/{course_code}")
def course_lookup(course_code:str):
    course=lookup_course(course_code,include_unverified=True)
    if course is None: raise HTTPException(status_code=404,detail="Course code not found in extracted AI & DS R2021 catalogue")
    return course
@app.get("/api/v1/catalogue/ai-ds/r2025/{curriculum_version}/{course_code}")
def course_lookup_r2025(curriculum_version:str,course_code:str):
    versions={"2025-26":"r2025_2025_26","2026-27-rev1":"r2025_rev1_2026_27"}
    catalogue_id=versions.get(curriculum_version)
    if catalogue_id is None: raise HTTPException(status_code=404,detail="Unknown R2025 curriculum version")
    course=lookup_course(course_code,include_unverified=True,catalogue_id=catalogue_id)
    if course is None: raise HTTPException(status_code=404,detail="Course code not found in the selected R2025 AI & DS catalogue")
    return course
