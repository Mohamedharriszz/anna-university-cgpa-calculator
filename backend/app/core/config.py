from pathlib import Path
import json
ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "regulations" / "registry.json"
def load_registry() -> dict:
    return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
