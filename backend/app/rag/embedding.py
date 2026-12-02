from functools import lru_cache

from fastembed import TextEmbedding

from app.models.knowledge import EMBEDDING_DIM

EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


@lru_cache(maxsize=1)
def _model() -> TextEmbedding:
    # Lần đầu chạy sẽ tải mô hình về máy (cần internet, vài trăm MB)
    return TextEmbedding(model_name=EMBEDDING_MODEL)


def embed_texts(texts: list[str]) -> list[list[float]]:
    vectors = [v.tolist() for v in _model().embed(texts)]
    if vectors and len(vectors[0]) != EMBEDDING_DIM:
        raise ValueError(
            f"Mô hình trả vector {len(vectors[0])} chiều, "
            f"nhưng DB cấu hình {EMBEDDING_DIM} chiều"
        )
    return vectors


def embed_query(text: str) -> list[float]:
    return embed_texts([text])[0]