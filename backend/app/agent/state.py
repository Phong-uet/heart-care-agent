from typing import TypedDict

from app.agent.rules import ThresholdValues
from app.models.bp_classification import ClassificationLevel


class BPAgentState(TypedDict, total=False):
    # --- đầu vào ---
    systolic: int
    diastolic: int
    heart_rate: int
    context: dict
    symptoms: list[str]
    thresholds: ThresholdValues
    recent_readings: list[tuple[int, int]]
    repeat_confirmed: bool

    # --- đầu ra ---
    quality_flags: list[str]
    guidance: list[str]
    needs_recheck: bool
    classification: ClassificationLevel | None
    is_emergency: bool
    outcome: str  # classified | recheck_required | urgent | emergency
    alert: dict | None
    patient_message: str