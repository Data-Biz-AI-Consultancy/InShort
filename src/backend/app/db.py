"""Engine, session, and schema bootstrap. No ingestion or AI calls."""

from collections.abc import Generator

from sqlalchemy import Connection, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_config
from app.models import APP_SCHEMA, Base, Preference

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


def ensure_article_rank_columns(connection: Connection) -> None:
    """Idempotent rank columns for existing databases (create_all is not migratory)."""
    connection.execute(
        text(
            f'ALTER TABLE "{APP_SCHEMA}".articles '
            f"ADD COLUMN IF NOT EXISTS ai_score DOUBLE PRECISION"
        )
    )
    connection.execute(
        text(
            f'ALTER TABLE "{APP_SCHEMA}".articles '
            f"ADD COLUMN IF NOT EXISTS ai_scored_at TIMESTAMPTZ"
        )
    )


_LEGACY_PREFERENCE_ENUM_VALUES = ("not_useful", "useful")


def ensure_preference_enum(connection: Connection) -> None:
    """Add any Preference values missing from an existing Postgres enum.

    ``create_all`` leaves existing enum types unchanged, so upgraded DBs and
    restored prod dumps need an explicit ``ALTER TYPE``. Legacy labels are
    added so row migration can read old values; they may remain on the type.
    """
    values = [member.value for member in Preference]
    for legacy in _LEGACY_PREFERENCE_ENUM_VALUES:
        if legacy not in values:
            values.append(legacy)
    for value in values:
        connection.execute(
            text(
                f'ALTER TYPE "{APP_SCHEMA}".article_preference '
                f"ADD VALUE IF NOT EXISTS '{value}'"
            )
        )


def migrate_preference_labels(connection: Connection) -> None:
    """Rewrite legacy preference values on article rows (idempotent)."""
    preference_type = f'"{APP_SCHEMA}".article_preference'
    for old, new in (("useful", "signal"), ("not_useful", "noise")):
        connection.execute(
            text(
                f'UPDATE "{APP_SCHEMA}".articles '
                f"SET preference = '{new}'::{preference_type} "
                f"WHERE preference = '{old}'::{preference_type}"
            )
        )


def init_db() -> None:
    """Ensure app schema exists, drop leftover public, create tables."""
    engine = get_engine()
    with engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{APP_SCHEMA}"'))
        # Postgres always seeds "public"; we do not use it.
        connection.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
    Base.metadata.create_all(bind=engine)
    # Postgres forbids using a newly added enum label until the ADD VALUE
    # transaction commits (UnsafeNewEnumValueUsage).
    with engine.begin() as connection:
        ensure_preference_enum(connection)
    with engine.begin() as connection:
        migrate_preference_labels(connection)
        ensure_article_rank_columns(connection)
