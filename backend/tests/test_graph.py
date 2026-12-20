from typing import get_args

from app.agent.graph import bp_graph
from app.agent.rules import (
    ALWAYS_EMERGENCY_SYMPTOMS,
    CRISIS_SYMPTOMS,
    SymptomCode,
    ThresholdValues,
)
from app.models.bp_classification import ClassificationLevel as L

T = ThresholdValues(130, 80, 140, 90, 180, 120)
GOOD = {
    "posture": "sitting",
    "arm_at_heart_level": True,
    "talked_during": False,
    "rested_before_minutes": 5,
}


def run(systolic, diastolic, context=None, symptoms=None, recent=None, repeat_confirmed=False):
    return bp_graph.invoke(
        {
            "systolic": systolic,
            "diastolic": diastolic,
            "heart_rate": 75,
            "context": GOOD if context is None else context,
            "symptoms": symptoms or [],
            "thresholds": T,
            "recent_readings": recent or [],
            "repeat_confirmed": repeat_confirmed,
        }
    )


def test_normal_reading_is_classified():
    r = run(118, 76)
    assert r["outcome"] == "classified"
    assert r["classification"] == L.normal
    assert r["alert"] is None


def test_stage2_reading_is_classified_without_alert():
    r = run(145, 92)
    assert r["outcome"] == "classified"
    assert r["classification"] == L.stage2
    assert r["alert"] is None


def test_bad_measurement_conditions_request_recheck():
    r = run(125, 80, context={**GOOD, "exercised_within_30min": True})
    assert r["outcome"] == "recheck_required"
    assert r["classification"] is None
    assert r["alert"] is None
    assert "recent_exercise" in r["quality_flags"]
    assert r["guidance"]


def test_crisis_with_chest_pain_is_emergency():
    r = run(190, 125, symptoms=["chest_pain"])
    assert r["outcome"] == "emergency"
    assert r["is_emergency"] is True
    assert r["alert"]["severity"] == "emergency"
    assert "115" in r["patient_message"]


def test_chest_pain_beats_quality_flags_even_with_normal_bp():
    r = run(118, 76, context={**GOOD, "talked_during": True}, symptoms=["chest_pain"])
    assert r["outcome"] == "emergency"
    assert r["alert"]["severity"] == "emergency"


def test_crisis_without_symptoms_is_urgent_not_recheck():
    r = run(190, 125, context={**GOOD, "talked_during": True})
    assert r["outcome"] == "urgent"
    assert r["is_emergency"] is False
    assert r["alert"]["severity"] == "urgent"
    assert r["classification"] == L.hypertensive_crisis


def test_severe_headache_alone_at_stage2_is_not_emergency():
    r = run(145, 92, symptoms=["severe_headache"])
    assert r["outcome"] == "classified"
    assert r["is_emergency"] is False


def test_severe_headache_at_crisis_level_is_emergency():
    r = run(185, 115, symptoms=["severe_headache"])
    assert r["outcome"] == "emergency"


def test_empty_context_and_duplicate_symptoms_do_not_crash():
    r = run(118, 76, context={}, symptoms=["chest_pain", "chest_pain"])
    assert r["symptoms"] == ["chest_pain"]
    assert r["outcome"] == "emergency"


def test_symptom_codes_match_rules():
    assert set(get_args(SymptomCode)) == ALWAYS_EMERGENCY_SYMPTOMS | CRISIS_SYMPTOMS

def test_repeating_a_shifted_reading_confirms_it():
    history = [(190, 125)] * 5

    first = run(118, 76, recent=history)
    assert first["outcome"] == "recheck_required"
    assert "abnormal_deviation_from_history" in first["quality_flags"]

    again = run(118, 76, recent=history, repeat_confirmed=True)
    assert again["outcome"] == "classified"
    assert again["classification"] == L.normal
