import random
from datetime import datetime, timedelta, timezone

from app.agent.persistence import LevelPoint, PersistenceConfig, analyze_persistence
from app.models.bp_classification import ClassificationLevel as L

AS_OF = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)


def lp(rows):
    """rows: (số ngày trước, tâm thu, tâm trương, mức)"""
    return [LevelPoint(AS_OF - timedelta(days=d), s, dia, level) for d, s, dia, level in rows]


STREAK = [
    (0, 150, 95, L.stage2),
    (1, 148, 94, L.stage2),
    (2, 152, 96, L.stage2),
    (3, 146, 93, L.stage2),
]


def test_sustained_stage2_is_detected():
    r = analyze_persistence(lp(STREAK), AS_OF)
    assert r.detected
    assert r.count == 4
    assert r.span_days == 3.0
    assert r.avg_systolic == 149.0
    assert r.avg_diastolic == 94.5


def test_too_few_readings_is_not_enough():
    rows = [(0, 150, 95, L.stage2), (3, 150, 95, L.stage2), (6, 150, 95, L.stage2)]
    r = analyze_persistence(lp(rows), AS_OF)
    assert not r.detected
    assert r.count == 3 and r.span_days == 6.0


def test_readings_within_one_day_are_not_enough():
    rows = [(d, 150, 95, L.stage2) for d in (0, 0.1, 0.2, 0.3)]
    r = analyze_persistence(lp(rows), AS_OF)
    assert not r.detected
    assert r.count == 4


def test_one_lower_reading_breaks_the_streak():
    rows = [
        (0, 150, 95, L.stage2),
        (1, 150, 95, L.stage2),
        (2, 135, 85, L.stage1),
        (3, 150, 95, L.stage2),
        (4, 150, 95, L.stage2),
        (5, 150, 95, L.stage2),
    ]
    r = analyze_persistence(lp(rows), AS_OF)
    assert not r.detected
    assert r.count == 2


def test_longer_streak_reports_full_length():
    rows = [(d, 150, 95, L.stage2) for d in range(6)]
    r = analyze_persistence(lp(rows), AS_OF)
    assert r.detected and r.count == 6 and r.span_days == 5.0


def test_crisis_level_readings_count_towards_the_streak():
    rows = [
        (0, 150, 95, L.stage2),
        (1, 185, 122, L.hypertensive_crisis),
        (2, 150, 95, L.stage2),
        (4, 186, 121, L.hypertensive_crisis),
    ]
    assert analyze_persistence(lp(rows), AS_OF).detected


def test_readings_older_than_the_lookback_are_ignored():
    rows = [(d, 150, 95, L.stage2) for d in (30, 31, 32, 33)]
    r = analyze_persistence(lp(rows), AS_OF)
    assert not r.detected and r.count == 0


def test_future_readings_are_ignored():
    future_normal = LevelPoint(AS_OF + timedelta(days=1), 118, 76, L.normal)
    r = analyze_persistence(lp(STREAK) + [future_normal], AS_OF)
    assert r.detected and r.count == 4


def test_input_order_does_not_matter():
    rows = lp(STREAK)
    random.Random(1).shuffle(rows)
    assert analyze_persistence(rows, AS_OF).detected


def test_custom_config_changes_the_decision():
    rows = lp([(d, 135, 85, L.stage1) for d in (0, 1, 2)])
    assert not analyze_persistence(rows, AS_OF).detected
    sensitive = PersistenceConfig(min_level=L.stage1, min_readings=3, min_span_days=2.0)
    assert analyze_persistence(rows, AS_OF, sensitive).detected