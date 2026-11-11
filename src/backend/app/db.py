"""Engine, session, and schema bootstrap. No ingestion or AI calls."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_config
from app.models import Base, Settings

_engine = None
_session_factory: sessionmaker[Session] | None = None


def get_engine():
    global _engine
    if _engine is None:
        _engine = create_engine(get_config().database_url, pool_pre_ping=True)
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(
            bind=get_engine(),
            autoflush=False,
            autocommit=False,
        )
    return _session_factory


def get_session() -> Generator[Session, None, None]:
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()


def init_db() -> None:
    get_engine()
    Base.metadata.create_all(bind=get_engine())
    session = get_session_factory()()
    try:
        if session.get(Settings, 1) is None:
            session.add(Settings(id=1))
            session.commit()
    finally:
        session.close()
