import copy, json
from pathlib import Path
import pytest
from app.services.programme_inventory import ProgrammeInventoryError, validate_programme_inventory

PATH=Path(__file__).resolve().parents[1]/"app"/"data"/"reference_registry"/"official_programme_inventory.json"
def load():
    return json.loads(PATH.read_text(encoding="utf-8"))

def test_five_official_snapshots_validate():
    result=validate_programme_inventory(load())
    assert result["snapshots"]==5
    assert result["programme_listings"]>150

def test_unsupported_scope_rejected():
    data=load(); data["scope"]["institution_scope"]="autonomous"
    with pytest.raises(ProgrammeInventoryError,match="unsupported institution scope"):
        validate_programme_inventory(data)

def test_calculation_and_course_verification_claims_stay_disabled():
    data=load(); data["scope"]["calculation_enabled"]=True
    with pytest.raises(ProgrammeInventoryError,match="cannot enable"):
        validate_programme_inventory(data)
    data=load(); data["snapshots"][0]["inventory_status"]="verified_reference"
    with pytest.raises(ProgrammeInventoryError,match="must not imply"):
        validate_programme_inventory(data)

def test_source_must_be_official_cac_https():
    data=load(); data["snapshots"][0]["source_url"]="https://example.com/catalogue"
    with pytest.raises(ProgrammeInventoryError,match="official CAC HTTPS"):
        validate_programme_inventory(data)

def test_duplicate_programme_within_snapshot_rejected():
    data=load(); group=data["snapshots"][0]["faculty_groups"][0]
    group["programmes"].append(group["programmes"][0])
    with pytest.raises(ProgrammeInventoryError,match="duplicate programme listing"):
        validate_programme_inventory(data)

def test_duplicate_snapshot_id_rejected():
    data=load(); data["snapshots"][1]["snapshot_id"]=data["snapshots"][0]["snapshot_id"]
    with pytest.raises(ProgrammeInventoryError,match="snapshot IDs must be unique"):
        validate_programme_inventory(data)
