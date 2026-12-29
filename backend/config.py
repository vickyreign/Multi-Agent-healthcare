"""Application configuration loaded from environment variables."""
from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Multi-Agent AI Healthcare Assistance System"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    DEMO_MODE_AUTO: bool = True

    JWT_SECRET_KEY: str = "dev-only-change-me-in-production-healthcare-ai-secret-key-2026"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440

    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'healthcare_ai.db').as_posix()}"

    GOOGLE_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_MB: int = 10

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    EMERGENCY_COUNTRY: str = "India"
    EMERGENCY_NUMBER: str = "112"
    AMBULANCE_NUMBER: str = "108"
    MENTAL_HEALTH_HELPLINE: str = "14416"

    @property
    def upload_path(self) -> Path:
        p = Path(self.UPLOAD_DIR)
        if not p.is_absolute():
            p = BASE_DIR / p
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def has_valid_gemini_key(self) -> bool:
        key = (self.GOOGLE_API_KEY or "").strip()
        if not key:
            return False
        placeholders = ("your_", "replace-", "changeme", "xxx", "demo")
        return not any(key.lower().startswith(p) for p in placeholders) and len(key) > 15


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
