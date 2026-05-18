"""
database.py
-----------
Engine + session. Backend is driven by settings.DATABASE_URL:

  sqlite:///./data/girlgeeks.db                     (default dev)
  postgresql+psycopg://user:pw@host:5432/girlgeeks  (Render free tier)

For Postgres, install psycopg[binary] and (optionally) pgvector.
The pgvector extension is only initialized if the URL is Postgres AND
the extension is available — see ensure_extensions().
"""
from __future__ import annotations

from sqlmodel import Session, SQLModel, create_engine

from app.core.config import settings
from app.core.logging import get_logger

log = get_logger(__name__)

_DB_URL = settings.DATABASE_URL
_IS_SQLITE = _DB_URL.startswith("sqlite")

_engine_kwargs: dict = {"echo": False, "pool_pre_ping": True}
if _IS_SQLITE:
    _engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(_DB_URL, **_engine_kwargs)


def create_db_and_tables() -> None:
    """Create all tables. Idempotent; safe at every startup.

    NOTE: For production use Alembic migrations instead — see alembic/.
    """
    # Import models so SQLModel metadata is populated before create_all.
    from app.models import (  # noqa: F401
        audit, content_models, evaluation, event, similarity, submission, team, user,
    )
    SQLModel.metadata.create_all(engine)
    ensure_extensions()


def ensure_extensions() -> None:
    """Best-effort: enable pgvector on Postgres. No-op on SQLite or on failure."""
    if _IS_SQLITE:
        return
    try:
        with engine.connect() as conn:
            conn.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS vector;")
            conn.commit()
        log.info("db.pgvector_enabled")
    except Exception as exc:  # pragma: no cover
        log.warning("db.pgvector_unavailable", error=str(exc))


def get_session():
    with Session(engine) as session:
        yield session


def is_postgres() -> bool:
    return not _IS_SQLITE
