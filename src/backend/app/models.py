"""Single-user Postgres schema.

This database is the tenant. A later multi-user deployment adds another database
per user. Do not add user_id, an accounts table, row-level security, or tenant
columns.

Plain Postgres only. Do not store embeddings or enable pgvector. If retrieval
later needs vectors, migrate this same database to the pgvector image and add
vector columns then.
"""

import enum
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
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


class Origin(enum.Enum):
    """Who produced a stored text row."""

    source = "source"
    ai = "ai"
    user = "user"


class NotionSaveStatus(enum.Enum):
    success = "success"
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
text_origin = _pg_enum(Origin, "text_origin")
notion_save_status = _pg_enum(NotionSaveStatus, "notion_save_status")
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


class Summary(Base):
    __tablename__ = "summaries"

    id: Mapped[int] = mapped_column(primary_key=True)
    article_id: Mapped[int] = mapped_column(
        ForeignKey("articles.id", ondelete="CASCADE"),
        index=True,
    )
    body: Mapped[str] = mapped_column(Text)
    origin: Mapped[Origin] = mapped_column(text_origin)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )


class Note(Base):
    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    article_id: Mapped[int] = mapped_column(
        ForeignKey("articles.id", ondelete="CASCADE"),
        index=True,
    )
    body: Mapped[str] = mapped_column(Text)
    origin: Mapped[Origin] = mapped_column(text_origin)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    article_id: Mapped[int] = mapped_column(
        ForeignKey("articles.id", ondelete="CASCADE"),
        index=True,
    )
    body: Mapped[str] = mapped_column(Text)
    origin: Mapped[Origin] = mapped_column(text_origin)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )


class Draft(Base):
    __tablename__ = "drafts"

    id: Mapped[int] = mapped_column(primary_key=True)
    article_id: Mapped[int] = mapped_column(
        ForeignKey("articles.id", ondelete="CASCADE"),
        index=True,
    )
    body: Mapped[str] = mapped_column(Text)
    origin: Mapped[Origin] = mapped_column(text_origin)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )


class NotionSave(Base):
    __tablename__ = "notion_saves"

    id: Mapped[int] = mapped_column(primary_key=True)
    article_id: Mapped[int] = mapped_column(
        ForeignKey("articles.id", ondelete="CASCADE"),
        index=True,
    )
    body: Mapped[str] = mapped_column(Text, default="", server_default=text("''"))
    origin: Mapped[Origin] = mapped_column(text_origin)
    status: Mapped[NotionSaveStatus] = mapped_column(notion_save_status)
    notion_url: Mapped[str | None] = mapped_column(Text)
    error_message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )


class Settings(Base):
    """One row (id = 1) for this database. API keys stay empty until entered."""

    __tablename__ = "settings"
    __table_args__ = (CheckConstraint("id = 1", name="settings_singleton"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    ollama_base_url: Mapped[str] = mapped_column(
        Text,
        default="https://ollama.com/v1",
        server_default=text("'https://ollama.com/v1'"),
    )
    ollama_api_key: Mapped[str] = mapped_column(Text, default="", server_default=text("''"))
    ollama_model: Mapped[str] = mapped_column(
        Text,
        default="gemma4:31b",
        server_default=text("'gemma4:31b'"),
    )
    include_instructions: Mapped[str] = mapped_column(
        Text,
        default="",
        server_default=text("''"),
    )
    skip_instructions: Mapped[str] = mapped_column(
        Text,
        default="",
        server_default=text("''"),
    )
    notion_token: Mapped[str] = mapped_column(Text, default="", server_default=text("''"))
    notion_database_id: Mapped[str] = mapped_column(
        Text,
        default="",
        server_default=text("''"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
