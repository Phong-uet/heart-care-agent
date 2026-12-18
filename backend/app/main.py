from fastapi import FastAPI

import app.models  # noqa: F401
from app.api import (
    auth,
    chat,
    doctor,
    doctor_medications,
    doctor_reminders,
    medications,
    notifications,
    readings,
    reminders,
    admin,
)
from app.scheduler import lifespan

app = FastAPI(title="BP Agent System", lifespan=lifespan)

app.include_router(auth.router)
app.include_router(readings.router)
app.include_router(doctor.router)
app.include_router(doctor_medications.router)
app.include_router(doctor_reminders.router)
app.include_router(medications.router)
app.include_router(reminders.router)
app.include_router(notifications.router)
app.include_router(chat.router)
app.include_router(admin.router)


@app.get("/health")
def health_check():
    return {"status": "ok"}