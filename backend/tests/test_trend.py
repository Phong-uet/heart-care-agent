from datetime import datetime, timedelta, timezone

from app.agent.trend import Point, TrendConfig, analyze_trend

AS_OF = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)


def pts(rows):
    """rows: danh sách (số ngày trước, tâm thu, tâm trương)"""
    return [Point(AS_OF - timedelta(days=d), s, dia) for d, s, dia in rows]


PREVIOUS = [(13, 120, 78), (11, 120, 78), (9, 120, 78)]


def recent(systolic, diastolic):
    return [(5, systolic, diastolic), (3, systolic, diastolic), (1, systolic, diastolic)]


def test_clear_rise_is_detected():
    r = analyze_trend(pts(PREVIOUS + recent(134, 84)), AS_OF)
    assert r.enough_data and r.detected
    assert r.systolic_change == 14.0
    assert r.diastolic_change == 6.0
    assert (r.recent_count, r.previous_count) == (3, 3)


def test_stable_readings_are_not_flagged():
    assert not analyze_trend(pts(PREVIOUS + recent(121, 79)), AS_OF).detected


def test_falling_readings_are_not_flagged():
    assert not analyze_trend(pts(PREVIOUS + recent(105, 68)), AS_OF).detected


def test_exact_systolic_threshold_is_detected_and_just_below_is_not():
    assert analyze_trend(pts(PREVIOUS + recent(130, 78)), AS_OF).detected
    assert not analyze_trend(pts(PREVIOUS + recent(129, 78)), AS_OF).detected


def test_diastolic_only_rise_is_detected():
    assert analyze_trend(pts(PREVIOUS + recent(120, 83)), AS_OF).detected


def test_not_enough_readings_in_a_window_means_no_conclusion():
    few_previous = [(13, 120, 78), (11, 120, 78)]
    r = analyze_trend(pts(few_previous + recent(150, 95)), AS_OF)
    assert not r.enough_data and not r.detected
    assert r.previous_count == 2

    few_recent = [(5, 150, 95), (3, 150, 95)]
    assert not analyze_trend(pts(PREVIOUS + few_recent), AS_OF).enough_data


def test_future_and_too_old_readings_are_ignored():
    base = pts(PREVIOUS + recent(121, 79))
    noisy = base + [
        Point(AS_OF + timedelta(days=1), 200, 120),
        Point(AS_OF - timedelta(days=20), 200, 120),
    ]
    assert analyze_trend(noisy, AS_OF).detected == analyze_trend(base, AS_OF).detected
    assert analyze_trend(noisy, AS_OF).recent_count == 3


def test_custom_config_changes_the_decision():
    rows = pts(PREVIOUS + recent(126, 80))  # tăng 6 mmHg tâm thu, 2 tâm trương
    assert not analyze_trend(rows, AS_OF).detected
    sensitive = TrendConfig(systolic_rise=5.0)
    assert analyze_trend(rows, AS_OF, sensitive).detected