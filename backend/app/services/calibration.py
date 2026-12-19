from dataclasses import dataclass
DEFAULT_THRESHOLDS={"grade":0.95,"course_code":0.93,"semester":0.95,"credit":0.98}
@dataclass(frozen=True)
class CalibrationDecision:
    calibrated_confidence: float
    decision: str
    reasons: tuple[str,...]
    threshold: float
    method: str="heuristic_threshold_not_empirically_calibrated"
def calibrate_confidence(raw_confidence:float,*,field_type:str,has_conflict:bool=False,threshold:float|None=None)->CalibrationDecision:
    if not 0<=raw_confidence<=1: raise ValueError("confidence must be between 0 and 1")
    effective=threshold if threshold is not None else DEFAULT_THRESHOLDS.get(field_type,0.92)
    if not 0<effective<=1: raise ValueError("threshold must be greater than 0 and at most 1")
    reasons=[]
    if has_conflict: reasons.append("conflicting extraction candidates")
    if raw_confidence<effective: reasons.append(f"raw OCR confidence below heuristic {effective:.2f} threshold")
    if reasons: return CalibrationDecision(raw_confidence,"manual_review",tuple(reasons),effective)
    return CalibrationDecision(raw_confidence,"candidate_for_review",("raw OCR confidence exceeds heuristic threshold; human verification still required",),effective)
