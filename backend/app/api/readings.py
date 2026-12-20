from dataclasses import asdict
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_patient
from app.db.session import get_db
from app.models.bp_classification import BPClassification
from app.models.bp_reading import BPReading
from app.models.patient_profile import PatientProfile
from app.schemas.reading import (
    AssessmentOut,
    ReadingCreate,
    ReadingOut,
    ReadingResult,
    TrendPoint,
    AdviceOut,
    ReadingListItem,
)
from app.services.agent_service import assess_reading
from app.schemas.chat import CitationOut
from app.services.advice_service import build_advice
from app.services.trend_service import check_trend
from app.services.persistence_service import check_persistence
from app.core.config import settings

router = APIRouter(prefix="/readings", tags=["readings"])


@router.post("", response_model=ReadingResult, status_code=status.HTTP_201_CREATED)
def create_reading(
    data: ReadingCreate,
    patient: PatientProfile = Depends(get_current_patient),
    db: Session = Depends(get_db),
):
    reading = BPReading(
        patient_id=patient.id,
        systolic=data.systolic,
        diastolic=data.diastolic,
        heart_rate=data.heart_rate,
        context=data.context,
        symptoms=list(data.symptoms),
        measured_at=data.measured_at or datetime.now(timezone.utc),
    )
    db.add(reading)
    db.flush()  # sinh reading.id để agent và các bảng liên quan tham chiếu

    result = assess_reading(db, patient, reading)
    db.commit()
    db.refresh(reading)

    # Dữ liệu đã được lưu xong; từ đây trở đi lỗi nào cũng không làm mất phép đo
    reading_out = ReadingOut.model_validate(reading)
    assessment = AssessmentOut(**asdict(result))

    if result.outcome == "classified":
        advice = build_advice(db, result.classification)
        if advice:
            assessment.advice = AdviceOut(
                text=advice.text,
                citations=[CitationOut(**asdict(c)) for c in advice.citations],
            )
        # Chạy sau cùng. Chỉ báo cho bác sĩ, không thay đổis gì trong phản hồi cho bệnh nhân
        check_trend(db, patient, reading)
        check_persistence(db, patient, reading)

    return ReadingResult(reading=reading_out, assessment=assessment)


@router.get("", response_model=list[ReadingListItem])
def list_readings(
    start: datetime | None = None,
    end: datetime | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    patient: PatientProfile = Depends(get_current_patient),
    db: Session = Depends(get_db),
):
    stmt = (
        select(BPReading, BPClassification.level)
        .outerjoin(BPClassification, BPClassification.reading_id == BPReading.id)
        .where(BPReading.patient_id == patient.id)
    )
    if start:
        stmt = stmt.where(BPReading.measured_at >= start)
    if end:
        stmt = stmt.where(BPReading.measured_at <= end)
    stmt = stmt.order_by(BPReading.measured_at.desc()).limit(limit).offset(offset)

    rows = db.execute(stmt).all()
    return [
        ReadingListItem.model_validate(reading).model_copy(update={"classification": level})
        for reading, level in rows
    ]


@router.get("/trend", response_model=list[TrendPoint])
def reading_trend(
    days: int = Query(7, ge=1, le=90),
    patient: PatientProfile = Depends(get_current_patient),
    db: Session = Depends(get_db),
):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    # Gom theo ngày theo múi giờ của dự án, không phải UTC
    day = func.date(func.timezone(settings.REMINDER_TIMEZONE, BPReading.measured_at)).label("day")
    stmt = (
        select(
            day,
            func.avg(BPReading.systolic),
            func.avg(BPReading.diastolic),
            func.avg(BPReading.heart_rate),
            func.count(),
        )
        .where(
            BPReading.patient_id == patient.id,
            BPReading.measured_at >= since,
            # chỉ tính các phép đo hợp lệ (đã được phân loại)
            BPReading.id.in_(select(BPClassification.reading_id)),
        )
        .group_by(day)
        .order_by(day)
    )
    rows = db.execute(stmt).all()
    return [
        TrendPoint(
            day=r[0],
            avg_systolic=round(float(r[1]), 1),
            avg_diastolic=round(float(r[2]), 1),
            avg_heart_rate=round(float(r[3]), 1),
            count=r[4],
        )
        for r in rows
    ]