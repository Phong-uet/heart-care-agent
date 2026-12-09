import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.agent.trend import DEFAULT_CONFIG, Point, TrendResult
from app.models.alert import AlertSeverity
from app.services import trend_service

NOW = datetime.now(timezone.utc)
PATIENT = SimpleNamespace(id=uuid.uuid4())
READING = SimpleNamespace(id=uuid.uuid4(), measured_at=NOW)


def points(recent_sys):
    rows = [(13, 120), (11, 120), (9, 120), (5, recent_sys), (3, recent_sys), (1, recent_sys)]
    return [Point(NOW - timedelta(days=d), s, 78) for d, s in rows]


class RecordingDB:
    def __init__(self):
        self.added = []
        self.committed = False
        self.rolled_back = False

    def add(self, obj):
        self.added.append(obj)

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True


def patch(monkeypatch, pts, warned):
    monkeypatch.setattr(trend_service, "_valid_points", lambda *a, **k: pts)
    monkeypatch.setattr(trend_service, "_recently_warned", lambda *a, **k: warned)


def test_rising_trend_creates_one_warning_alert(monkeypatch):
    patch(monkeypatch, points(135), warned=False)
    db = RecordingDB()
    assert trend_service.check_trend(db, PATIENT, READING) is True
    assert db.committed and len(db.added) == 1
    alert = db.added[0]
    assert alert.severity == AlertSeverity.warning
    assert alert.message.startswith(trend_service.TREND_PREFIX)
    assert alert.reading_id == READING.id


def test_no_second_alert_during_cooldown(monkeypatch):
    patch(monkeypatch, points(135), warned=True)
    db = RecordingDB()
    assert trend_service.check_trend(db, PATIENT, READING) is False
    assert db.added == [] and not db.committed


def test_stable_readings_create_no_alert(monkeypatch):
    patch(monkeypatch, points(121), warned=False)
    db = RecordingDB()
    assert trend_service.check_trend(db, PATIENT, READING) is False
    assert db.added == []


def test_database_failure_never_raises():
    class BrokenDB(RecordingDB):
        def execute(self, *args, **kwargs):
            raise RuntimeError("db lỗi")

    db = BrokenDB()
    assert trend_service.check_trend(db, PATIENT, READING) is False
    assert db.rolled_back


def test_message_contains_numbers_and_fits_the_column():
    result = TrendResult(True, True, 4, 3, 134.0, 85.0, 120.0, 78.0)
    message = trend_service.build_trend_message(result, DEFAULT_CONFIG)
    assert message.startswith(trend_service.TREND_PREFIX)
    assert "120 → 134" in message and "78 → 85" in message
    assert len(message) <= 500