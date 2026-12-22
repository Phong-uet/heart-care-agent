from app.models.alert import AlertSeverity as S
from app.services.doctor_dashboard import priority_rank, top_severity


def test_top_severity_picks_the_most_serious():
    assert top_severity([]) is None
    assert top_severity([S.warning]) == S.warning
    assert top_severity([S.warning, S.urgent]) == S.urgent
    assert top_severity([S.warning, S.emergency, S.urgent]) == S.emergency


def test_priority_order():
    assert priority_rank(S.emergency) < priority_rank(S.urgent) < priority_rank(S.warning)
    assert priority_rank(S.warning) < priority_rank(None)


def test_patients_sort_by_priority_then_name():
    patients = [("An", None), ("Bình", S.warning), ("Chi", S.emergency), ("Dũng", S.emergency)]
    ordered = sorted(patients, key=lambda p: (priority_rank(p[1]), p[0]))
    assert [name for name, _ in ordered] == ["Chi", "Dũng", "Bình", "An"]


def test_effective_threshold_schema_covers_all_threshold_values():
    from dataclasses import asdict

    from app.schemas.doctor import EffectiveThresholdOut
    from app.services.agent_service import DEFAULT_THRESHOLDS

    assert set(asdict(DEFAULT_THRESHOLDS)) <= set(EffectiveThresholdOut.model_fields)