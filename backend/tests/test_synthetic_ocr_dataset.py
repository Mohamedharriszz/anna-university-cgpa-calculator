import json
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
GENERATOR=ROOT/"backend/tools/generate_synthetic_ocr_set.py"
OUT=ROOT/"artifacts/synthetic_ocr_10"

def test_generator_creates_ten_labelled_synthetic_images(tmp_path):
    out=tmp_path/"dataset"
    subprocess.run([sys.executable,str(GENERATOR),"--out",str(out)],check=True)
    manifest=json.loads((out/"ground_truth.json").read_text())
    assert len(manifest["images"])==10
    assert len(list(out.glob("synthetic_*.png")))==10
    assert "not independent validation" in manifest["classification"].lower()
    assert all(item["expected_rows"] for item in manifest["images"])

def test_zero_to_o_reference_is_explicitly_auditable():
    fixture=json.loads((ROOT/"backend/tests/fixtures/anna_real_results_ground_truth.json").read_text())
    rows=[r for e in fixture["examinations"] for r in e["rows"]]
    assert any(r["subject_code"]=="SBB015" and r["grade"]=="O" for r in rows)
