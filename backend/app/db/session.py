"""Database engine/session management."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings


def _enable_sqlite_fk(dbapi_connection, _connection_record) -> None:  # pragma: no cover - sqlite only
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@lru_cache
def get_engine(database_url: str, echo: bool = False) -> Engine:
    kwargs: dict = {"echo": echo, "future": True}
    if database_url.startswith("sqlite"):
        from sqlalchemy.pool import StaticPool

        if ":memory:" in database_url:
            kwargs["poolclass"] = StaticPool
            kwargs["connect_args"] = {"check_same_thread": False}
        else:
            kwargs["connect_args"] = {"check_same_thread": False}
    else:
        kwargs["pool_pre_ping"] = True
    engine = create_engine(database_url, **kwargs)
    if database_url.startswith("sqlite"):
        event.listen(engine, "connect", _enable_sqlite_fk)
    return engine


@lru_cache
def get_session_factory(database_url: str, echo: bool = False) -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(database_url, echo), expire_on_commit=False, future=True)


def session_factory_for(settings: Settings) -> sessionmaker[Session]:
    return get_session_factory(settings.database_url, settings.db_echo)


def get_db(request=None):  # FastAPI dependency
    settings = get_settings()
    factory = session_factory_for(settings)
    db: Session = factory()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@contextmanager
def session_scope(factory: sessionmaker[Session]) -> Iterator[Session]:
    """Context-managed session for workers/jobs."""
    db = factory()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
