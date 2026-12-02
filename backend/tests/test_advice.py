import uuid

from app.models.bp_classification import ClassificationLevel as L
from app.rag.retriever import RetrievedChunk
from app.services import advice_service


def make_chunk(score=0.7, content="## Vận động: Đi bộ đều đặn."):
    return RetrievedChunk(
        chunk_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        document_title="Tài liệu A",
        source_name="Nguồn A",
        source_url=None,
        content=content,
        score=score,
    )


class FakeDB:
    def __init__(self):
        self.rolled_back = False

    def rollback(self):
        self.rolled_back = True


def test_only_non_crisis_levels_have_queries():
    assert set(advice_service.ADVICE_QUERIES) == {L.normal, L.elevated, L.stage1, L.stage2}


def test_crisis_level_gets_no_advice_and_does_not_search(monkeypatch):
    def must_not_be_called(*args, **kwargs):
        raise AssertionError("không được truy xuất kho tri thức cho mức cơn tăng huyết áp")

    monkeypatch.setattr(advice_service, "retrieve", must_not_be_called)
    assert advice_service.build_advice(FakeDB(), L.hypertensive_crisis) is None
    assert advice_service.build_advice(FakeDB(), None) is None


def test_retrieval_failure_never_raises(monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("embedding không khả dụng")

    monkeypatch.setattr(advice_service, "retrieve", broken)
    db = FakeDB()
    assert advice_service.build_advice(db, L.stage1) is None
    assert db.rolled_back


def test_nothing_relevant_gives_none(monkeypatch):
    monkeypatch.setattr(advice_service, "retrieve", lambda *a, **k: [])
    assert advice_service.build_advice(FakeDB(), L.stage2) is None


def test_relevant_passage_gives_grounded_advice(monkeypatch):
    monkeypatch.setattr(advice_service, "retrieve", lambda *a, **k: [make_chunk()])
    advice = advice_service.build_advice(FakeDB(), L.normal)
    assert advice is not None
    assert "Đi bộ đều đặn" in advice.text
    assert len(advice.citations) == 1