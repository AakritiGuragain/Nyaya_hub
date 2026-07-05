from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "NyayaHub API"
    VERSION: str = "0.1.0"
    TIMEZONE: str = "Asia/Kathmandu"
    API_V1_STR: str = "/api/v1"

    GEMINI_API_KEY: Optional[str] = None
    GROQ_API_KEY: Optional[str] = None
    DATABASE_URL: str = "postgresql://nyayahub:nyayahub@localhost:5433/nyayahub"

    JWT_SECRET: str = "dev-secret-change-in-production"
    JWT_EXPIRE_DAYS: int = 30
    GOOGLE_CLIENT_ID: Optional[str] = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
