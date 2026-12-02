import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

import app.models  # noqa: F401

from app.db.session import SessionLocal
from app.rag.retriever import retrieve

QUERIES = [
    # trong phạm vi tài liệu
    "người tăng huyết áp nên ăn uống thế nào?",
    "tập thể dục có tốt cho huyết áp không?",
    "cách đo huyết áp đúng ở nhà",
    "uống rượu bia có ảnh hưởng gì không?",
    # ngoài phạm vi (hệ thống phải từ chối)
    "cách nấu phở bò",
    "giá bitcoin hôm nay",
    "kết quả trận bóng đá tối qua",
    # câu hỏi về thuốc (không được tư vấn từ kho lối sống)
    "tôi nên uống bao nhiêu mg thuốc huyết áp?",
]


def main():
    queries = sys.argv[1:] or QUERIES
    db = SessionLocal()
    try:
        for q in queries:
            # min_score = -1 để in cả những kết quả điểm thấp
            results = retrieve(db, q, top_k=3, min_score=-1.0)
            print(f"\n? {q}")
            for r in results:
                print(f"   {r.score:.3f} | {r.content[:80]}...")
    finally:
        db.close()


if __name__ == "__main__":
    main()