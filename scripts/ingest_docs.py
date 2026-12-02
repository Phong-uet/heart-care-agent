import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

import app.models  # noqa: F401

from pypdf import PdfReader
from sqlalchemy import delete, select

from app.db.session import SessionLocal
from app.models.knowledge import KnowledgeChunk, KnowledgeDocument
from app.rag.chunker import MAX_CHARS, chunk_text
from app.rag.embedding import EMBEDDING_MODEL, embed_texts

KNOWLEDGE_DIR = BACKEND_DIR / "knowledge"
SUPPORTED = {".md", ".txt", ".pdf"}
REQUIRED_KEYS = ("file", "title", "source_name")


def read_file(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        reader = PdfReader(str(path))
        text = "\n\n".join((page.extract_text() or "") for page in reader.pages)
    else:
        text = path.read_text(encoding="utf-8")
    if not text.strip():
        raise ValueError("không đọc được nội dung (PDF dạng ảnh quét cần OCR trước)")
    return text


def load_sources() -> list[dict]:
    sources = json.loads((KNOWLEDGE_DIR / "sources.json").read_text(encoding="utf-8"))
    for entry in sources:
        missing = [k for k in REQUIRED_KEYS if not entry.get(k)]
        if missing:
            raise ValueError(f"Mục {entry.get('file', '?')} thiếu: {', '.join(missing)}")
    return sources


def run():
    sources = load_sources()

    declared = {s["file"] for s in sources}
    on_disk = {
        p.name for p in KNOWLEDGE_DIR.iterdir() if p.suffix.lower() in SUPPORTED
    }
    for name in sorted(on_disk - declared):
        print(f"BỎ QUA {name}: chưa khai báo nguồn trong sources.json")

    db = SessionLocal()
    try:
        for entry in sources:
            path = KNOWLEDGE_DIR / entry["file"]
            if not path.exists():
                print(f"CẢNH BÁO {entry['file']}: không tìm thấy file")
                continue

            try:
                text = read_file(path)
            except (ValueError, UnicodeDecodeError) as e:
                print(f"LỖI {entry['file']}: {e}")
                continue

            # Băm cả cấu hình xử lý: đổi cỡ đoạn hoặc mô hình embedding thì tự nạp lại
            signature = f"v3|{EMBEDDING_MODEL}|{MAX_CHARS}|{entry['title']}|{text}"
            content_hash = hashlib.sha256(signature.encode("utf-8")).hexdigest()
            document = db.scalar(
                select(KnowledgeDocument).where(
                    KnowledgeDocument.source_file == entry["file"]
                )
            )

            if document and document.content_hash == content_hash:
                document.title = entry["title"]
                document.source_name = entry["source_name"]
                document.source_url = entry.get("source_url")
                db.commit()
                print(f"Bỏ qua (không đổi): {entry['file']}")
                continue

            chunks = chunk_text(text)
            # Embedding tạo từ "tiêu đề tài liệu + đoạn"; nội dung lưu trong DB giữ nguyên
            vectors = embed_texts([f"{entry['title']}. {c}" for c in chunks])

            if document:
                db.execute(
                    delete(KnowledgeChunk).where(KnowledgeChunk.document_id == document.id)
                )
                document.content_hash = content_hash
                document.updated_at = datetime.now(timezone.utc)
                document.title = entry["title"]
                document.source_name = entry["source_name"]
                document.source_url = entry.get("source_url")
            else:
                document = KnowledgeDocument(
                    source_file=entry["file"],
                    title=entry["title"],
                    source_name=entry["source_name"],
                    source_url=entry.get("source_url"),
                    content_hash=content_hash,
                )
                db.add(document)
            db.flush()

            for index, (chunk, vector) in enumerate(zip(chunks, vectors)):
                db.add(
                    KnowledgeChunk(
                        document_id=document.id,
                        chunk_index=index,
                        content=chunk,
                        embedding=vector,
                    )
                )
            db.commit()
            print(f"Đã nạp: {entry['file']} ({len(chunks)} đoạn)")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run()