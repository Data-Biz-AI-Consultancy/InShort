"""Minimal single-user Postgres schema: sources + articles.

This database is the tenant. A later multi-user deployment adds another database
per user. Do not add user_id, an accounts table, row-level security, or tenant
columns.

Plain Postgres only. Do not store embeddings or enable pgvector.
"""

import enum
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Text,
    func,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class SourcePriority(enum.Enum):
    high = "high"
    normal = "normal"


class CaptureStatus(enum.Enum):
    full = "full"
    partial = "partial"
    failed = "failed"


class IngestStatus(enum.Enum):
    pending = "pending"
    fetching = "fetching"
    ready = "ready"
    failed = "failed"


class Preference(enum.Enum):
    useful = "useful"
    not_useful = "not_useful"


def _pg_enum(enum_cls: type[enum.Enum], name: str) -> Enum:
    return Enum(
        enum_cls,
        name=name,
        values_callable=lambda members: [member.value for member in members],
    )


source_priority = _pg_enum(SourcePriority, "source_priority")
capture_status = _pg_enum(CaptureStatus, "capture_status")
ingest_status = _pg_enum(IngestStatus, "ingest_status")
article_preference = _pg_enum(Preference, "article_preference")


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(Text)
    feed_url: Mapped[str] = mapped_column(Text, unique=True)
    priority: Mapped[SourcePriority] = mapped_column(
        source_priority,
        default=SourcePriority.normal,
        server_default=text("'normal'"),
    )
    enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
    )
    ingest_status: Mapped[IngestStatus] = mapped_column(
        ingest_status,
        default=IngestStatus.pending,
        server_default=text("'pending'"),
    )
    last_fetch_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    freshness_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )


class Article(Base):
    """Triage flags are independent booleans, not a single status."""

    __tablename__ = "articles"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int | None] = mapped_column(
        ForeignKey("sources.id", ondelete="SET NULL"),
        index=True,
    )
    canonical_url: Mapped[str] = mapped_column(Text, unique=True)
    title: Mapped[str] = mapped_column(Text, default="", server_default=text("''"))
    author: Mapped[str | None] = mapped_column(Text)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    extracted_text: Mapped[str] = mapped_column(Text, default="", server_default=text("''"))
    capture_status: Mapped[CaptureStatus] = mapped_column(capture_status)
    capture_note: Mapped[str] = mapped_column(Text, default="", server_default=text("''"))
    opened: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("false"),
    )
    skipped: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("false"),
    )
    save_worthy: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("false"),
    )
    share_worthy: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("false"),
    )
    preference: Mapped[Preference | None] = mapped_column(article_preference)
    preference_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
