import logging
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.models.bp_classification import ClassificationLevel
from app.rag.answer import Citation, compose_extractive
from app.rag.retriever import retrieve

logger = logging.getLogger(__name__)

# Truy vấn cố định theo mức phân loại. Mức cơn tăng huyết áp cố ý không có mục nào ở đây.
# Nếu truy vấn không ra đoạn nào, hãy viết lại cho gần cách diễn đạt trong tài liệu
# thay vì hạ ngưỡng MIN_SCORE.
ADVICE_QUERIES = {
    ClassificationLevel.normal: "duy trì lối sống lành mạnh để giữ huyết áp ổn định",
    ClassificationLevel.elevated: "lối sống lành mạnh để kiểm soát huyết áp",
    ClassificationLevel.stage1: "chế độ ăn và vận động cho người tăng huyết áp",
    ClassificationLevel.stage2: "chế độ ăn và vận động cho người tăng huyết áp",
}


@dataclass
class Advice:
    text: str
    citations: list[Citation] = field(default_factory=list)


def build_advice(db: Session, level: ClassificationLevel | None) -> Advice | None:
    """Trả về lời khuyên có nguồn, hoặc None nếu không có gì phù hợp.
    Không bao giờ ném lỗi: tư vấn chỉ là phần bổ sung, không được làm hỏng luồng chính."""
    query = ADVICE_QUERIES.get(level)
    if query is None:
        return None

    try:
        answer = compose_extractive(retrieve(db, query))
    except Exception:
        logger.exception("Không tạo được lời khuyên cho mức %s", level)
        db.rollback()
        return None

    if not answer.grounded:
        return None
    return Advice(text=answer.text, citations=answer.citations)