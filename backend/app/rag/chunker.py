import re

# Mô hình embedding nhỏ hoạt động tốt hơn với đoạn ngắn.
# Điều chỉnh lại con số này khi đã nạp tài liệu thật.
MAX_CHARS = 300

_HEADING = re.compile(r"#{1,6}\s")
# Văn bản chép từ trình duyệt hoặc trình soạn thảo đôi khi có dạng "\## Tiêu đề"
_ESCAPED_HEADING = re.compile(r"(?m)^[ \t]*\\(?=#)")


def _split_long(paragraph: str, max_chars: int) -> list[str]:
    """Cắt một đoạn quá dài theo câu; câu nào vẫn quá dài thì cắt cứng."""
    sentences = re.split(r"(?<=[.!?])\s+", paragraph)
    pieces: list[str] = []
    current = ""
    for sentence in sentences:
        while len(sentence) > max_chars:
            if current:
                pieces.append(current)
                current = ""
            pieces.append(sentence[:max_chars])
            sentence = sentence[max_chars:]
        if current and len(current) + 1 + len(sentence) > max_chars:
            pieces.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    if current:
        pieces.append(current)
    return pieces


def chunk_text(text: str, max_chars: int = MAX_CHARS) -> list[str]:
    """Chia theo đoạn văn, gắn tiêu đề vào đoạn văn ngay sau nó,
    rồi gộp các đoạn ngắn liền nhau cho đến khi gần đủ max_chars."""
    text = _ESCAPED_HEADING.sub("", text)
    raw = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]

    paragraphs: list[str] = []
    pending_heading = ""
    for p in raw:
        if "\n" not in p and _HEADING.match(p):
            pending_heading = f"{pending_heading} {p}".strip()
            continue
        p = re.sub(r"\s+", " ", p)
        paragraphs.append(f"{pending_heading}: {p}" if pending_heading else p)
        pending_heading = ""
    if pending_heading:
        paragraphs.append(pending_heading)

    units: list[str] = []
    for paragraph in paragraphs:
        if len(paragraph) > max_chars:
            units.extend(_split_long(paragraph, max_chars))
        else:
            units.append(paragraph)

    chunks: list[str] = []
    current = ""
    for unit in units:
        if current and len(current) + 1 + len(unit) > max_chars:
            chunks.append(current)
            current = unit
        else:
            current = f"{current} {unit}".strip()
    if current:
        chunks.append(current)
    return chunks