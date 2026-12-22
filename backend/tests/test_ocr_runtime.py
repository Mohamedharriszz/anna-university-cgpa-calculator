from PIL import Image

from app.services import ocr_runtime


def test_local_provider_uses_cached_paddle_without_gemini(monkeypatch):
    calls = []

    class Paddle:
        def extract(self, image):
            calls.append("paddle")
            return [ocr_runtime.OCRToken("AU1234", 0.9, (0, 0, 10, 10), "paddleocr")]

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("OCR_PROVIDER", "gemini")
    monkeypatch.setattr(ocr_runtime, "_paddle_engine", lambda: Paddle())
    monkeypatch.setattr(ocr_runtime, "_tesseract_engine", lambda: None)

    tokens = ocr_runtime.extract_tokens(Image.new("RGB", (100, 100), "white"))

    assert tokens[0].text == "AU1234"
    assert calls == ["paddle"]


def test_gemini_is_preferred_when_key_is_configured(monkeypatch):
    class Gemini:
        def extract(self, image):
            return [ocr_runtime.OCRToken("SEMESTER IV", 0.0, None, "gemini")]

    monkeypatch.setenv("GEMINI_API_KEY", "test-only-not-a-real-key")
    monkeypatch.setenv("OCR_PROVIDER", "gemini")
    monkeypatch.setattr(ocr_runtime, "GeminiOCRAdapter", Gemini)
    monkeypatch.setattr(
        ocr_runtime,
        "_paddle_engine",
        lambda: (_ for _ in ()).throw(AssertionError("local fallback should not run")),
    )

    tokens = ocr_runtime.extract_tokens(Image.new("RGB", (100, 100), "white"))

    assert tokens[0].engine == "gemini"
    assert tokens[0].confidence == 0.0


def test_gemini_failure_falls_back_to_paddleocr(monkeypatch):
    class BrokenGemini:
        def extract(self, image):
            raise TimeoutError("simulated timeout")

    class Paddle:
        def extract(self, image):
            return [ocr_runtime.OCRToken("CS3451", 0.8, (0, 0, 10, 10), "paddleocr")]

    monkeypatch.setenv("GEMINI_API_KEY", "test-only-not-a-real-key")
    monkeypatch.setenv("OCR_PROVIDER", "gemini")
    monkeypatch.setattr(ocr_runtime, "GeminiOCRAdapter", BrokenGemini)
    monkeypatch.setattr(ocr_runtime, "_paddle_engine", lambda: Paddle())

    tokens = ocr_runtime.extract_tokens(Image.new("RGB", (100, 100), "white"))

    assert tokens[0].text == "CS3451"
    assert tokens[0].engine == "paddleocr"


def test_local_provider_skips_gemini_and_falls_back_to_tesseract(monkeypatch):
    class BrokenPaddle:
        def extract(self, image):
            raise ocr_runtime.OCREngineUnavailable("PaddleOCR unavailable")

    class Tesseract:
        def extract(self, image):
            return [ocr_runtime.OCRToken("AD3501", 0.7, (0, 0, 10, 10), "tesseract")]

    def unexpected_gemini():
        raise AssertionError("Gemini must be skipped when OCR_PROVIDER=local")

    monkeypatch.setenv("GEMINI_API_KEY", "test-only-not-a-real-key")
    monkeypatch.setenv("OCR_PROVIDER", "local")
    monkeypatch.setattr(ocr_runtime, "GeminiOCRAdapter", unexpected_gemini)
    monkeypatch.setattr(ocr_runtime, "_paddle_engine", lambda: BrokenPaddle())
    monkeypatch.setattr(ocr_runtime, "_tesseract_engine", lambda: Tesseract())

    tokens = ocr_runtime.extract_tokens(Image.new("RGB", (100, 100), "white"))

    assert tokens[0].text == "AD3501"
    assert tokens[0].engine == "tesseract"



def test_gemini_rate_limit_falls_back_without_logging_provider_message(monkeypatch, caplog):
    class RateLimitedGemini:
        def extract(self, image):
            raise RuntimeError("429 RESOURCE_EXHAUSTED private-document-marker")

    class Paddle:
        def extract(self, image):
            return [ocr_runtime.OCRToken("CS3451", 0.8, (0, 0, 10, 10), "paddleocr")]

    monkeypatch.setenv("GEMINI_API_KEY", "test-only-not-a-real-key")
    monkeypatch.setenv("OCR_PROVIDER", "gemini")
    monkeypatch.setattr(ocr_runtime, "GeminiOCRAdapter", RateLimitedGemini)
    monkeypatch.setattr(ocr_runtime, "_paddle_engine", lambda: Paddle())

    tokens = ocr_runtime.extract_tokens(Image.new("RGB", (100, 100), "white"))

    assert tokens[0].engine == "paddleocr"
    assert tokens[0].text == "CS3451"
    assert "private-document-marker" not in caplog.text


def test_gemini_provider_unavailable_falls_back_to_paddleocr(monkeypatch):
    class UnavailableGemini:
        def extract(self, image):
            raise ocr_runtime.OCREngineUnavailable("Gemini SDK unavailable")

    class Paddle:
        def extract(self, image):
            return [ocr_runtime.OCRToken("AD3501", 0.8, (0, 0, 10, 10), "paddleocr")]

    monkeypatch.setenv("GEMINI_API_KEY", "test-only-not-a-real-key")
    monkeypatch.setenv("OCR_PROVIDER", "gemini")
    monkeypatch.setattr(ocr_runtime, "GeminiOCRAdapter", UnavailableGemini)
    monkeypatch.setattr(ocr_runtime, "_paddle_engine", lambda: Paddle())

    tokens = ocr_runtime.extract_tokens(Image.new("RGB", (100, 100), "white"))

    assert tokens[0].engine == "paddleocr"
    assert tokens[0].text == "AD3501"
