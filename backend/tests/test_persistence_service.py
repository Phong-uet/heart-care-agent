import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.agent.persistence import DEFAULT_PERSISTENCE, LevelPoint, PersistenceResult
from app.models.alert import AlertSeverity
from app.models.bp_classification import ClassificationLevel as L
from app.services import persistence_service

NOW = datetime.now(timezone.utc)
PATIENT = SimpleNamespace(id=uuid.uuid4())
READING = SimpleNamespace(id=uuid.uuid4(), measured_at=NOW)


def streak(level):
    return [LevelPoint(NOW - timedelta(days=d), 150, 95, level) for d in range(5)]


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


def patch(monkeypatch, points, warned):
    monkeypatch.setattr(persistence_service, "_level_points", lambda *a, **k: points)
    monkeypatch.setattr(persistence_service, "_recently_warned", lambda *a, **k: warned)


def test_sustained_stage2_creates_one_warning(monkeypatch):
    patch(monkeypatch, streak(L.stage2), warned=False)
    db = RecordingDB()
    assert persistence_service.check_persistence(db, PATIENT, READING) is True
    assert db.committed and len(db.added) == 1
    alert = db.added[0]
    assert alert.severity == AlertSeverity.warning
    assert alert.message.startswith(persistence_service.PERSISTENT_PREFIX)
    assert alert.reading_id == READING.id


def test_no_second_alert_during_cooldown(monkeypatch):
    patch(monkeypatch, streak(L.stage2), warned=True)
    db = RecordingDB()
    assert persistence_service.check_persistence(db, PATIENT, READING) is False
    assert db.added == [] and not db.committed


def test_stage1_only_is_not_flagged_by_default(monkeypatch):
    patch(monkeypatch, streak(L.stage1), warned=False)
    db = RecordingDB()
    assert persistence_service.check_persistence(db, PATIENT, READING) is False
    assert db.added == []


def test_database_failure_never_raises():
    class BrokenDB(RecordingDB):
        def execute(self, *args, **kwargs):
            raise RuntimeError("db lỗi")

    db = BrokenDB()
    assert persistence_service.check_persistence(db, PATIENT, READING) is False
    assert db.rolled_back


def test_message_contains_numbers_and_fits_the_column():
    result = PersistenceResult(True, 5, 6.0, 150.0, 95.0)
    message = persistence_service.build_persistence_message(result, DEFAULT_PERSISTENCE)
    assert message.startswith(persistence_service.PERSISTENT_PREFIX)
    assert "5 lần" in message and "150/95" in message
    assert "độ 2" in message
    assert len(message) <= 500