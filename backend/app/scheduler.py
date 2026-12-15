import asyncio
import logging
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI

from app.core.config import settings
from app.db.session import SessionLocal
from app.services.scheduler_service import run_due_reminders

# Dùng logger của uvicorn để dòng log hiện ra trong terminal
logger = logging.getLogger("uvicorn.error")


def _tick() -> None:
    db = SessionLocal()
    try:
        created = run_due_reminders(db)
        if created:
            logger.info("Đã tạo %s thông báo nhắc nhở", created)
    except Exception:
        logger.exception("Lỗi khi sinh thông báo nhắc nhở")
        db.rollback()
    finally:
        db.close()


async def _loop() -> None:
    while True:
        await asyncio.to_thread(_tick)
        await asyncio.sleep(settings.SCHEDULER_INTERVAL_SECONDS)


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(_loop()) if settings.SCHEDULER_ENABLED else None
    try:
        yield
    finally:
        if task:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task