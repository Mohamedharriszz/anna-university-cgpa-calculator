# OCR evaluation and limitations

## Implemented pipeline
- OpenCV/Pillow preprocessing and image validation.
- Optional PaddleOCR 3.x `predict()` response parsing and PaddleOCR 2.x `ocr()` response parsing.
- Tesseract fallback when PaddleOCR is unavailable or cannot initialise/infer.
- PyMuPDF page rasterisation for scanned PDFs.
- Bounding-box-based reading-line reconstruction.
- Candidate parsing for course code, grade and semester.
- Per-field raw OCR confidence triage.

## Confidence thresholds
The current thresholds are heuristic review triggers, not statistically calibrated probabilities:
- Course code: 0.93
- Grade: 0.95
- Semester: 0.95
- Credit: 0.98 (credits are not accepted from OCR for calculation)

Every candidate remains marked for human review, even when the raw engine score exceeds its threshold. The output explicitly labels the method as `heuristic_threshold_not_empirically_calibrated`.

## Evaluation status
- Unit tests cover PaddleOCR v2/v3 response shapes, Tesseract token boxes, fallback selection, PDF page limits, scanned-PDF token propagation, field-specific thresholds and image-pixel limits.
- Synthetic Tesseract smoke testing demonstrated that a Roman numeral can be misread (for example, I as a vertical mark). The parser therefore leaves the semester unresolved rather than guessing.
- No representative, labelled student-result dataset has yet been evaluated. Precision, recall, character error rate and field-level accuracy are therefore unknown.
- PaddleOCR adapters are unit-tested with mocked API responses; a live PaddlePaddle/PaddleOCR model installation and real-image benchmark remain pending.
- Real student result samples must be supplied voluntarily and handled locally/with consent before any accuracy claim or threshold recalibration.

## Safety limits
- 12 MB maximum per file, 48 MB per batch, 8 files per batch, 30 PDF pages, 9 megapixels per rendered PDF page, 30 megapixels per uploaded image.
- Original images are processed in memory and are not stored by the application.
- Review corrections can be exported as a JSON file in the user's browser. There is no server-side result-record database in this stage.
