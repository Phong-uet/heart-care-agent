import pytest

from app.agent.rules import (
    ThresholdValues,
    classify_bp,
    has_emergency_symptoms,
    validate_quality,
    is_confirmed_by_repeat,
)
from app.models.bp_classification import ClassificationLevel as L

DEFAULT = ThresholdValues(130, 80, 140, 90, 180, 120)
GOOD_CONTEXT = {
    "posture": "sitting",
    "arm_at_heart_level": True,
    "talked_during": False,
    "rested_before_minutes": 5,
}


# ---------- Phân loại ----------

@pytest.mark.parametrize(
    "systolic, diastolic, expected",
    [
        (118, 76, L.normal),
        (125, 75, L.elevated),
        (129, 79, L.elevated),
        (132, 84, L.stage1),
        (135, 70, L.stage1),
        (120, 85, L.stage1),
        (145, 92, L.stage2),
        (140, 89, L.stage2),
        (130, 95, L.stage2),
        (179, 119, L.stage2),
        (180, 120, L.hypertensive_crisis),
        (185, 110, L.hypertensive_crisis),
        (150, 125, L.hypertensive_crisis),
    ],
)
def test_classify_default_thresholds(systolic, diastolic, expected):
    assert classify_bp(systolic, diastolic, DEFAULT) == expected


def test_classify_uses_personal_thresholds():
    personal = ThresholdValues(135, 85, 145, 95, 180, 120)
    assert classify_bp(132, 84, personal) == L.elevated
    assert classify_bp(132, 84, DEFAULT) == L.stage1


# ---------- Chất lượng đo ----------

def test_clean_reading_has_no_flags():
    r = validate_quality(GOOD_CONTEXT, 125, 80, [], DEFAULT)
    assert r.flags == []
    assert not r.needs_recheck


def test_empty_context_does_not_crash():
    r = validate_quality({}, 125, 80, [], DEFAULT)
    assert r.flags == []


@pytest.mark.parametrize(
    "key, value, expected_flag",
    [
        ("rested_before_minutes", 2, "insufficient_rest"),
        ("exercised_within_30min", True, "recent_exercise"),
        ("caffeine_or_smoking_within_30min", True, "recent_caffeine_or_smoking"),
        ("talked_during", True, "talked_during_measurement"),
        ("arm_at_heart_level", False, "arm_position_invalid"),
        ("posture", "lying", "posture_invalid"),
    ],
)
def test_single_quality_flag_requires_recheck(key, value, expected_flag):
    context = {**GOOD_CONTEXT, key: value}
    r = validate_quality(context, 125, 80, [], DEFAULT)
    assert expected_flag in r.flags
    assert r.needs_recheck
    assert len(r.guidance) == len(r.flags)


def test_deviation_from_history_is_flagged():
    history = [(120, 78), (118, 76), (122, 80)]
    r = validate_quality(GOOD_CONTEXT, 175, 100, history, DEFAULT)
    assert "abnormal_deviation_from_history" in r.flags
    assert r.needs_recheck


def test_deviation_needs_enough_history():
    history = [(120, 78), (118, 76)]
    r = validate_quality(GOOD_CONTEXT, 175, 100, history, DEFAULT)
    assert "abnormal_deviation_from_history" not in r.flags


def test_crisis_reading_is_never_blocked_by_quality_flags():
    context = {**GOOD_CONTEXT, "talked_during": True}
    r = validate_quality(context, 190, 125, [], DEFAULT)
    assert "talked_during_measurement" in r.flags
    assert not r.needs_recheck


def test_non_numeric_rest_value_does_not_crash():
    context = {**GOOD_CONTEXT, "rested_before_minutes": "năm phút"}
    r = validate_quality(context, 125, 80, [], DEFAULT)
    assert "insufficient_rest" not in r.flags


# ---------- Triệu chứng nguy hiểm ----------

@pytest.mark.parametrize(
    "symptoms, level, expected",
    [
        ([], L.normal, False),
        (["chest_pain"], L.normal, True),
        (["stroke_signs"], L.stage1, True),
        (["shortness_of_breath"], L.elevated, True),
        (["severe_headache"], L.stage2, False),
        (["severe_headache"], L.hypertensive_crisis, True),
        (["vision_changes", "confusion"], L.hypertensive_crisis, True),
        (["unknown_symptom"], L.hypertensive_crisis, False),
    ],
)
def test_emergency_symptoms(symptoms, level, expected):
    assert has_emergency_symptoms(symptoms, level) == expected

def test_repeat_within_tolerance_confirms():
    assert is_confirmed_by_repeat(118, 76, [(120, 78)])
    assert is_confirmed_by_repeat(118, 76, [(128, 86)])  # đúng 10 mmHg
    assert not is_confirmed_by_repeat(118, 76, [(129, 76)])  # tâm thu chênh 11
    assert not is_confirmed_by_repeat(118, 76, [(118, 87)])  # tâm trương chênh 11
    assert not is_confirmed_by_repeat(118, 76, [])


def test_repeat_confirmation_only_removes_the_deviation_flag():
    history = [(120, 78), (118, 76), (122, 80)]

    r = validate_quality(GOOD_CONTEXT, 175, 100, history, DEFAULT, repeat_confirmed=True)
    assert "abnormal_deviation_from_history" not in r.flags
    assert not r.needs_recheck

    bad_context = {**GOOD_CONTEXT, "talked_during": True}
    r = validate_quality(bad_context, 175, 100, history, DEFAULT, repeat_confirmed=True)
    assert "talked_during_measurement" in r.flags
    assert r.needs_recheck

def test_a_few_old_crisis_readings_do_not_make_a_normal_reading_look_abnormal():
    # Trung bình là 153 nên 112 sẽ bị coi là lệch; trung vị là 125 nên không
    history = [(125, 80)] * 6 + [(195, 125)] * 4
    r = validate_quality(GOOD_CONTEXT, 112, 74, history, DEFAULT)
    assert "abnormal_deviation_from_history" not in r.flags
    assert not r.needs_recheck


def test_history_dominated_by_high_readings_still_flags_a_normal_one():
    # Giới hạn đã biết: nếu đa số lịch sử đều cao thì số đo bình thường vẫn bị nghi ngờ.
    # Lối thoát là đo lặp để xác nhận (repeat_confirmed).
    history = [(190, 125)] * 6 + [(120, 78)] * 4
    r = validate_quality(GOOD_CONTEXT, 118, 76, history, DEFAULT)
    assert "abnormal_deviation_from_history" in r.flags
    assert r.needs_recheck

    confirmed = validate_quality(GOOD_CONTEXT, 118, 76, history, DEFAULT, repeat_confirmed=True)
    assert not confirmed.needs_recheck