from dataclasses import dataclass
@dataclass(frozen=True)
class CalibrationDecision:
    calibrated_confidence: float
    decision: str
    reasons: tuple[str,...]
def calibrate_confidence(raw_confidence: float, *, field_type: str, has_conflict: bool=False, threshold: float=0.92) -> CalibrationDecision:
    if not 0<=raw_confidence<=1: raise ValueError("confidence must be between 0 and 1")
    reasons=[]
    if has_conflict: reasons.append("conflicting extraction candidates")
    if raw_confidence<threshold: reasons.append(f"confidence below {threshold:.2f} threshold")
    if reasons: return CalibrationDecision(raw_confidence,"manual_review",tuple(reasons))
    return CalibrationDecision(raw_confidence,"candidate_for_review",("high-confidence extraction; verify against source",))
