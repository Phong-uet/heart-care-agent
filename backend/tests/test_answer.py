import uuid

from app.rag.answer import NO_INFO_MESSAGE, compose_extractive
from app.rag.retriever import RetrievedChunk


def make(score, content="Nội dung", doc=None):
    return RetrievedChunk(
        chunk_id=uuid.uuid4(),
        document_id=doc or uuid.uuid4(),
        document_title="Tài liệu A",
        source_name="Nguồn A",
        source_url=None,
        content=content,
        score=score,
    )


def test_no_chunks_gives_no_info():
    a = compose_extractive([])
    assert a.text == NO_INFO_MESSAGE
    assert not a.grounded
    assert a.citations == []


def test_weak_passage_next_to_strong_one_is_dropped():
    a = compose_extractive([make(0.45, "Đoạn yếu"), make(0.70, "Đoạn mạnh")])
    assert "Đoạn mạnh" in a.text
    assert "Đoạn yếu" not in a.text


def test_at_most_two_passages():
    a = compose_extractive([make(0.70, f"Đoạn {i}") for i in range(5)])
    assert a.text.count("•") == 2


def test_same_document_is_cited_once():
    doc = uuid.uuid4()
    a = compose_extractive([make(0.70, "Một", doc), make(0.68, "Hai", doc)])
    assert len(a.citations) == 1
    assert a.text.count("[1]") == 2


def test_heading_marker_is_removed():
    a = compose_extractive([make(0.70, "## Vận động: Đi bộ đều đặn.")])
    assert "##" not in a.text
    assert "Vận động: Đi bộ đều đặn." in a.text
    assert a.grounded

def test_heading_markers_are_removed_everywhere_including_escaped_ones():
    a = compose_extractive([make(0.70, "Mở đầu. ## Tiêu đề: Nội dung. \\## Mục sau: Thêm ý.")])
    assert "#" not in a.text
    assert "\\" not in a.text
    assert "Tiêu đề: Nội dung." in a.text