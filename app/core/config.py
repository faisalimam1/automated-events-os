"""
config.py
---------
Single source of truth for environment-driven configuration.
Values come from a .env file or process env. Imported anywhere the app
needs a setting — never read os.getenv directly outside this module.
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import List

from dotenv import load_dotenv

load_dotenv()


def _csv(name: str, default: str = "") -> List[str]:
    raw = os.getenv(name, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


def _bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


class Settings:
    """Resolved settings, loaded once on import."""

    # ── Paths ─────────────────────────────────────────────────────────────────
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    SUBMISSIONS_DIR: Path = DATA_DIR / "submissions"

    # ── Environment ───────────────────────────────────────────────────────────
    ENV: str = os.getenv("ENV", "development")  # development | staging | production
    DEBUG: bool = _bool("DEBUG", default=ENV != "production")

    # ── Database ──────────────────────────────────────────────────────────────
    #   sqlite:///./data/girlgeeks.db          (default)
    #   postgresql+psycopg://user:pw@host/db   (Render free Postgres)
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(BASE_DIR / 'data' / 'girlgeeks.db').as_posix()}",
    )

    # ── Logging ───────────────────────────────────────────────────────────────
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").upper()
    LOG_FORMAT: str = os.getenv("LOG_FORMAT", "json")  # json | console

    # ── CORS ──────────────────────────────────────────────────────────────────
    CORS_ORIGINS: List[str] = _csv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://localhost:3000,http://localhost:4173",
    )

    # ── Auth ──────────────────────────────────────────────────────────────────
    JWT_SECRET: str = os.getenv("JWT_SECRET", "change-this-in-production-please")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_DAYS: int = int(os.getenv("JWT_EXPIRE_DAYS", "7"))
    ADMIN_EMAILS: List[str] = _csv("ADMIN_EMAILS")
    JUDGE_EMAILS: List[str] = _csv("JUDGE_EMAILS")
    MENTOR_EMAILS: List[str] = _csv("MENTOR_EMAILS")
    PASSWORD_RESET_TTL_MINUTES: int = int(os.getenv("PASSWORD_RESET_TTL_MINUTES", "30"))
    EMAIL_VERIFY_TTL_HOURS: int = int(os.getenv("EMAIL_VERIFY_TTL_HOURS", "48"))

    # ── AI / models ───────────────────────────────────────────────────────────
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    GROQ_MODEL_SECONDARY: str = os.getenv("GROQ_MODEL_SECONDARY", "llama-3.1-8b-instant")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash-latest")
    EMBED_MODEL: str = os.getenv("EMBED_MODEL", "all-MiniLM-L6-v2")
    WHISPER_MODEL: str = os.getenv("WHISPER_MODEL", "tiny")
    ENABLE_DIARIZATION: bool = _bool("ENABLE_DIARIZATION", False)
    ENABLE_SLIDE_OCR: bool = _bool("ENABLE_SLIDE_OCR", False)
    ENABLE_INCLUSIVE_CHECK: bool = _bool("ENABLE_INCLUSIVE_CHECK", True)
    JUDGE_DISAGREEMENT_THRESHOLD: float = float(os.getenv("JUDGE_DISAGREEMENT_THRESHOLD", "2.0"))

    # ── Rate limiting ─────────────────────────────────────────────────────────
    RATE_LIMIT_SUBMIT: str = os.getenv("RATE_LIMIT_SUBMIT", "5/minute")
    RATE_LIMIT_LOGIN: str = os.getenv("RATE_LIMIT_LOGIN", "10/minute")
    RATE_LIMIT_CONTENT: str = os.getenv("RATE_LIMIT_CONTENT", "20/minute")
    RATE_LIMIT_DEFAULT: str = os.getenv("RATE_LIMIT_DEFAULT", "60/minute")

    # ── Uploads ───────────────────────────────────────────────────────────────
    MAX_PPT_BYTES: int = int(os.getenv("MAX_PPT_BYTES", str(25 * 1024 * 1024)))    # 25 MB
    MAX_VIDEO_BYTES: int = int(os.getenv("MAX_VIDEO_BYTES", str(200 * 1024 * 1024)))  # 200 MB
    ALLOWED_PPT_MIME: List[str] = _csv(
        "ALLOWED_PPT_MIME",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    )
    ALLOWED_VIDEO_MIME: List[str] = _csv(
        "ALLOWED_VIDEO_MIME",
        "video/mp4,video/webm,video/quicktime,video/x-matroska",
    )

    # ── Background queue ──────────────────────────────────────────────────────
    REDIS_URL: str = os.getenv("REDIS_URL", "")  # empty → run inline (dev)
    QUEUE_NAME: str = os.getenv("QUEUE_NAME", "girlgeeks-default")

    # ── Email (SMTP) ──────────────────────────────────────────────────────────
    SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    SMTP_FROM: str = os.getenv("SMTP_FROM", SMTP_USER or "noreply@girlgeeks.local")
    ADMIN_NOTIFY_EMAIL: str = os.getenv("ADMIN_NOTIFY_EMAIL", "")
    APP_BASE_URL: str = os.getenv("APP_BASE_URL", "http://localhost:5173")

    # ── External integrations ────────────────────────────────────────────────
    SLACK_WEBHOOK_URL: str = os.getenv("SLACK_WEBHOOK_URL", "")
    SLACK_BOT_TOKEN: str = os.getenv("SLACK_BOT_TOKEN", "")
    DISCORD_WEBHOOK_URL: str = os.getenv("DISCORD_WEBHOOK_URL", "")
    GOOGLE_SERVICE_ACCOUNT_JSON: str = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "")
    GOOGLE_SHEET_ID: str = os.getenv("GOOGLE_SHEET_ID", "")
    GOOGLE_FORM_WEBHOOK_SECRET: str = os.getenv("GOOGLE_FORM_WEBHOOK_SECRET", "")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    s = Settings()
    s.DATA_DIR.mkdir(parents=True, exist_ok=True)
    s.SUBMISSIONS_DIR.mkdir(parents=True, exist_ok=True)
    return s


settings = get_settings()
