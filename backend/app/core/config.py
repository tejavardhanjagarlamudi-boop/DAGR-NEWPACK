"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Typed application settings loaded from `.env` and environment variables."""

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "D.A.G.R — Intelligent Business Analytics Platform"
    APP_ENV: str = "development"
    PORT: int = 8090
    LOG_LEVEL: str = "INFO"

    DATABASE_URL: str = "sqlite:///./storage/analytics.db"
    LANGGRAPH_CHECKPOINT_DB: str = "./storage/checkpoints.db"

    JWT_SECRET_KEY: str = "dev-only-insecure-secret-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173,http://localhost:3000"

    UPLOAD_DIR: str = "./storage/uploads"
    CHARTS_DIR: str = "./storage/charts"
    REPORTS_DIR: str = "./storage/reports"
    MAX_UPLOAD_SIZE_MB: int = 25

    LLM_PROVIDER: str = "rule_based"
    LLM_TIMEOUT_SECONDS: int = 20
    LLM_RATE_LIMIT_PER_MINUTE: int = 30

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta/openai/"

    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"

    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-5-sonnet-latest"

    LOCAL_LLM_BASE_URL: str = "http://localhost:11434/v1"
    LOCAL_LLM_MODEL: str = "llama3.1:8b"
    LOCAL_LLM_API_KEY: str = "ollama"

    DEFAULT_FORECAST_HORIZON: int = Field(default=6, ge=1, le=24)

    @property
    def cors_origins_list(self) -> List[str]:
        """Return parsed list of CORS origins."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def max_upload_bytes(self) -> int:
        """Maximum allowed upload size in bytes."""
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    def ensure_directories(self) -> None:
        """Create local storage directories if they do not exist."""
        for dir_path in (self.UPLOAD_DIR, self.CHARTS_DIR, self.REPORTS_DIR):
            Path(dir_path).mkdir(parents=True, exist_ok=True)
        Path(self.LANGGRAPH_CHECKPOINT_DB).parent.mkdir(parents=True, exist_ok=True)
        if self.DATABASE_URL.startswith("sqlite:///"):
            db_file = self.DATABASE_URL.replace("sqlite:///", "", 1)
            if db_file != ":memory:":
                Path(db_file).parent.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance."""
    settings = Settings()
    settings.ensure_directories()
    return settings
