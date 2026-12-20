import re
import uuid
from dataclasses import dataclass, field

from app.rag.retriever import RetrievedChunk

NO_INFO_MESSAGE = (
    "Mình chưa tìm thấy thông tin phù hợp trong tài liệu y khoa đã được duyệt của hệ thống. "
    "Bạn hãy hỏi bác sĩ phụ trách để được tư vấn chính xác."
)

MAX_PASSAGES = 2
# Chỉ giữ đoạn có điểm không thấp hơn đoạn tốt nhất quá ngần này.
# Con số khởi đầu, cần hiệu chỉnh cùng ngưỡng MIN_SCORE khi có tài liệu thật.
RELATIVE_MARGIN = 0.10


@dataclass
class Citation:
    index: int
    document_title: str
    source_name: str
    source_url: str | None


@dataclass
class RagAnswer:
    text: str
    citations: list[Citation] = field(default_factory=list)
    grounded: bool = False  # True nghĩa là câu trả lời có nguồn trong kho tri thức


def _clean(content: str) -> str:
    """Bỏ dấu đề mục markdown ở đầu hoặc giữa đoạn (khi nhiều mục được gộp chung một đoạn)."""
    return re.sub(r"(^|\s)\\?#{1,6}\s+", r"\1", content).strip()


def compose_extractive(chunks: list[RetrievedChunk]) -> RagAnswer:
    """Hiển thị nguyên văn các đoạn đã duyệt, kèm số nguồn. Không sinh thêm nội dung nào."""
    if not chunks:
        return RagAnswer(text=NO_INFO_MESSAGE, grounded=False)

    ranked = sorted(chunks, key=lambda c: -c.score)
    top = ranked[0].score
    selected = [c for c in ranked if c.score >= top - RELATIVE_MARGIN][:MAX_PASSAGES]

    citations: list[Citation] = []
    index_of: dict[uuid.UUID, int] = {}
    lines: list[str] = []
    for c in selected:
        if c.document_id not in index_of:
            index_of[c.document_id] = len(citations) + 1
            citations.append(
                Citation(
                    index=index_of[c.document_id],
                    document_title=c.document_title,
                    source_name=c.source_name,
                    source_url=c.source_url,
                )
            )
        lines.append(f"• {_clean(c.content)} [{index_of[c.document_id]}]")

    text = (
        "Theo tài liệu y khoa đã được duyệt của hệ thống:\n\n"
        + "\n".join(lines)
        + "\n\nĐây là thông tin tham khảo chung, không thay thế ý kiến của bác sĩ phụ trách."
    )
    return RagAnswer(text=text, citations=citations, grounded=True)