"""Fast OCR provider selection with cached local engines and Gemini fallback.

Gemini is preferred only when GEMINI_API_KEY is configured. Any cloud-provider
failure falls back to the local OCR engines; extracted fields remain unverified.
"""
from __future__ import annotations

import logging
import os
import time
from functools import lru_cache
from io import BytesIO

from PIL import Image

from app.services.ocr import (
    OCRToken,
    OCREngineUnavailable,
    PaddleOCRAdapter,
    TesseractAdapter,
)

logger = logging.getLogger(__name__)

PROMPT = """Transcribe this Anna University semester marksheet exactly.
Read every table column independently, including faint or low-contrast text.
Never omit a row or column because its text is faint. Preserve the original
reading order. For each course row, emit one line in this exact order:
SEMESTER | COURSE_CODE | COURSE_TITLE | GRADE | CREDITS | RESULT
Repeat the semester value on every course row when it is shown in a merged
cell or shared heading. If a field is unreadable, write [unclear] in that
field; do not shift adjacent column values left or guess a replacement.
Include every visible course code, title, grade, credit value, semester
heading, result status and table row. Keep ambiguous characters as seen.
Return transcription only, with no explanation or markdown. This is OCR
transcription, not academic interpretation. Do not calculate GPA or CGPA."""


@lru_cache(maxsize=1)
def _paddle_engine() -> PaddleOCRAdapter:
    return PaddleOCRAdapter()


@lru_cache(maxsize=1)
def _tesseract_engine() -> TesseractAdapter:
    return TesseractAdapter()


@lru_cache(maxsize=1)
def _gemini_client(api_key: str, timeout_ms: int):
    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise OCREngineUnavailable("Gemini SDK is not installed") from exc
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=timeout_ms),
    )


class GeminiOCRAdapter:
    def __init__(self) -> None:
        self.api_key = os.getenv("GEMINI_API_KEY", "").strip()
        self.model = os.getenv("GEMINI_OCR_MODEL", "gemini-3.5-flash-lite").strip()
        self.timeout_ms = max(5000, min(
            int(os.getenv("GEMINI_OCR_TIMEOUT_MS", "25000")), 60000
        ))
        if not self.api_key:
            raise OCREngineUnavailable("GEMINI_API_KEY is not configured")

    def extract(self, image: Image.Image) -> list[OCRToken]:
        from google.genai import types

        output = BytesIO()
        image.convert("RGB").save(output, format="PNG", optimize=True)
        client = _gemini_client(self.api_key, self.timeout_ms)
        response = client.models.generate_content(
            model=self.model,
            contents=[
                PROMPT,
                types.Part.from_bytes(data=output.getvalue(), mime_type="image/png"),
            ],
            config=types.GenerateContentConfig(
                temperature=0,
                max_output_tokens=6000,
            ),
        )
        text = (getattr(response, "text", None) or "").strip()
        if not text:
            raise RuntimeError("Gemini returned an empty OCR transcription")
        # Gemini's transcription has no word-level bounding boxes or calibrated
        # OCR confidence. Keep it as a single raw-text token with zero confidence
        # so downstream review safeguards do not treat it as verified.
        return [OCRToken(text=text, confidence=0.0, box=None, engine="gemini")]


def extract_pdf_text(pdf_bytes: bytes) -> str | None:
    """Transcribe a scanned/mixed PDF in one Gemini request when configured.

    Returns None when Gemini is not configured or the request fails, allowing
    the caller to use the page-by-page local OCR fallback.
    """
    if os.getenv("OCR_PROVIDER", "gemini").strip().lower() == "local":
        return None
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    started = time.perf_counter()
    try:
        from google.genai import types
        timeout_ms = max(5000, min(
            int(os.getenv("GEMINI_OCR_TIMEOUT_MS", "25000")), 60000
        ))
        model = os.getenv("GEMINI_OCR_MODEL", "gemini-3.5-flash-lite").strip()
        client = _gemini_client(api_key, timeout_ms)
        response = client.models.generate_content(
            model=model,
            contents=[
                PROMPT + " Transcribe every page in this PDF, in page order. "
                "Start each page with a clear PAGE N heading.",
                types.Part.from_bytes(data=pdf_bytes, mime_type="application/pdf"),
            ],
            config=types.GenerateContentConfig(
                temperature=0,
                max_output_tokens=12000,
            ),
        )
        text = (getattr(response, "text", None) or "").strip()
        logger.info("Gemini PDF OCR finished in %d ms (text_returned=%s)", round((time.perf_counter()-started)*1000), bool(text))
        return text or None
    except Exception as exc:
        logger.warning("Gemini PDF OCR failed after %d ms; using page-level fallback (%s)", round((time.perf_counter()-started)*1000), type(exc).__name__)
        return None


def extract_tokens(image: Image.Image) -> list[OCRToken]:
    """Use Gemini first when configured; otherwise use cached local OCR.

    Cloud failures (quota, network, timeout, unavailable model) are logged
    without logging the key or document and fall back to local OCR.
    """
    provider = os.getenv("OCR_PROVIDER", "gemini").strip().lower()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if provider != "local" and api_key:
        started = time.perf_counter()
        try:
            tokens = GeminiOCRAdapter().extract(image)
            logger.info("Gemini image OCR finished in %d ms", round((time.perf_counter()-started)*1000))
            return tokens
        except Exception as exc:
            logger.warning("Gemini OCR failed after %d ms; using local fallback (%s)", round((time.perf_counter()-started)*1000), type(exc).__name__)

    processed = image
    try:
        return _paddle_engine().extract(processed)
    except OCREngineUnavailable as paddle_error:
        try:
            return _tesseract_engine().extract(processed)
        except OCREngineUnavailable as tess_error:
            raise RuntimeError(
                f"No OCR engine is available. PaddleOCR: {paddle_error}. "
                f"Tesseract: {tess_error}"
            ) from tess_error
