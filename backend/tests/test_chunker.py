from app.rag.chunker import chunk_text


def test_empty_text_gives_no_chunks():
    assert chunk_text("") == []
    assert chunk_text("  \n\n  ") == []


def test_short_text_is_one_chunk():
    assert chunk_text("Một đoạn ngắn.") == ["Một đoạn ngắn."]


def test_chunks_respect_max_size():
    text = "\n\n".join(f"Đây là câu số {i}. " * 10 for i in range(40))
    chunks = chunk_text(text, max_chars=300)
    assert len(chunks) > 1
    assert all(len(c) <= 300 for c in chunks)


def test_very_long_sentence_is_hard_cut():
    chunks = chunk_text("a" * 2500, max_chars=1000)
    assert len(chunks) == 3
    assert all(len(c) <= 1000 for c in chunks)


def test_no_content_is_lost():
    text = "\n\n".join(f"Đoạn {i}. Nội dung thử nghiệm. Thêm một câu nữa." for i in range(30))
    chunks = chunk_text(text, max_chars=200)
    assert "".join("".join(chunks).split()) == "".join(text.split())

def test_heading_stays_with_following_paragraph():
    text = "Đoạn mở đầu khá dài. " * 5 + "\n\n## Tiêu đề\n\nNội dung của mục."
    chunks = chunk_text(text, max_chars=120)
    assert not any(c.rstrip().endswith("## Tiêu đề") for c in chunks)
    assert any("## Tiêu đề: Nội dung của mục." in c for c in chunks)