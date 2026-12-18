"""Database engine & session management (SQLAlchemy 2.0)."""
import os
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import NullPool, QueuePool

from app.core.config import settings


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""
    pass


def _build_engine():
    if settings.DB_TYPE == "postgresql":
        return create_engine(
            settings.database_url,
            poolclass=QueuePool,
            pool_size=10,
            max_overflow=20,
            pool_timeout=30,
            pool_recycle=3600,
            pool_pre_ping=True,   # verify connections before use
            echo=settings.DEBUG,
        )
    # SQLite (development)
    os.makedirs(os.path.dirname(settings.DB_PATH) or ".", exist_ok=True)
    return create_engine(
        settings.database_url,
        poolclass=NullPool,
        connect_args={"check_same_thread": False},
        echo=settings.DEBUG,
    )


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator:
    """FastAPI dependency yielding a scoped DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables. In production prefer Alembic migrations."""
    from app import models  # noqa: F401  (register models)
    Base.metadata.create_all(bind=engine)