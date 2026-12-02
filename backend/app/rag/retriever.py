import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge import KnowledgeChunk, KnowledgeDocument
from app.rag.embedding import embed_query

# TẠM THỜI. Phải hiệu chỉnh bằng dữ liệu thật ở Bước 9 trước khi tin dùng.
MIN_SCORE = 0.40


@dataclass
class RetrievedChunk:
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    document_title: str
    source_name: str
    source_url: str | None
    content: str
    score: float


def retrieve(
    db: Session,
    query: str,
    top_k: int = 4,
    min_score: float = MIN_SCORE,
) -> list[RetrievedChunk]:
    """Trả về các đoạn liên quan, đã loại những đoạn dưới ngưỡng điểm.
    Kết quả rỗng nghĩa là kho tri thức không có thông tin phù hợp."""
    distance = KnowledgeChunk.embedding.cosine_distance(embed_query(query))
    rows = db.execute(
        select(KnowledgeChunk, KnowledgeDocument, distance.label("distance"))
        .join(KnowledgeDocument, KnowledgeDocument.id == KnowledgeChunk.document_id)
        .where(KnowledgeDocument.is_active.is_(True))
        .order_by(distance)
        .limit(top_k)
    ).all()

    results = []
    for chunk, document, dist in rows:
        score = 1.0 - float(dist)  # độ tương đồng cosine, càng gần 1 càng giống
        if score >= min_score:
            results.append(
                RetrievedChunk(
                    chunk_id=chunk.id,
                    document_id=document.id,
                    document_title=document.title,
                    source_name=document.source_name,
                    source_url=document.source_url,
                    content=chunk.content,
                    score=score,
                )
            )
    return results