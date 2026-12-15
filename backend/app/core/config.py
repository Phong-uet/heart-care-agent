from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    DATABASE_URL: str
    JWT_SECRET_KEY: str = "change-this-secret-in-production"
    JWT_ALGORITHM: str = "HS256"
    REMINDER_TIMEZONE: str = "Asia/Ho_Chi_Minh"
    SCHEDULER_ENABLED: bool = True
    SCHEDULER_INTERVAL_SECONDS: int = 60
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 giờ

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")


settings = Settings()