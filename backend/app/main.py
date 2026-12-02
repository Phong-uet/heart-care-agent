from fastapi import FastAPI

import app.models  # noqa: F401
from app.api import (
    auth,
    chat,
    doctor,
    doctor_medications,
    medications,
    readings,
)

app = FastAPI(title="BP Agent System")

app.include_router(auth.router)
app.include_router(readings.router)
app.include_router(doctor.router)
app.include_router(doctor_medications.router)
app.include_router(medications.router)
app.include_router(chat.router)


@app.get("/health")
def health_check():
    return {"status": "ok"}