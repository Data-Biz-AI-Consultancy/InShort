"""Article queue, notes, chat, summaries, drafts, and Notion saves."""

from datetime import datetime, timezone

from sqlalchemy import case, select
from sqlalchemy.orm import Session

from app.errors import ConfigError, NotFoundError, UpstreamError
from app.export_data import enum_value
from app.models import (
    Article,
    Draft,
    Message,
    Note,
    NotionSave,
    NotionSaveStatus,
    Origin,
    Preference,
    Settings,
    Source,
    SourcePriority,
    Summary,
)
from app.notion_client import compose_body, save_page
from app.ollama import complete_chat
from app.prompts import bound_source, chat_messages, draft_messages, summary_messages
from app.serialize import article_list_item, draft_dict, notion_dict, text_dict


def list_articles(session: Session, preference: str | None = None) -> list[dict]:
    rank = case((Source.priority == SourcePriority.high, 0), else_=1)
    query = (
        select(Article, Source)
        .outerjoin(Source, Article.source_id == Source.id)
        .order_by(rank, Article.published_at.desc().nulls_last(), Article.id.desc())
    )
    if preference == "none":
        query = query.where(Article.preference.is_(None))
    elif preference in {member.value for member in Preference}:
        query = query.where(Article.preference == Preference(preference))
    elif preference is not None:
        raise ConfigError("preference must be useful, not_useful, or none.")
    pairs = session.execute(query).all()
    summaries = _latest_summaries(session, [article.id for article, _source in pairs])
    return [
        article_list_item(article, source, summaries.get(article.id))
        for article, source in pairs
    ]


def article_detail(session: Session, article_id: int) -> dict:
    article = require_article(session, article_id)
    source = session.get(Source, article.source_id) if article.source_id else None
    summary = session.scalar(
        select(Summary.body)
        .where(Summary.article_id == article.id)
        .order_by(Summary.id.desc())
    )
    notes = session.scalars(
        select(Note).where(Note.article_id == article.id).order_by(Note.id.asc())
    ).all()
    messages = session.scalars(
        select(Message).where(Message.article_id == article.id).order_by(Message.id.asc())
    ).all()
    draft = session.scalar(
        select(Draft).where(Draft.article_id == article.id).order_by(Draft.id.desc())
    )
    notion = session.scalar(
        select(NotionSave)
        .where(NotionSave.article_id == article.id)
        .order_by(NotionSave.id.desc())
    )
    detail = article_list_item(article, source, summary)
    detail.update(
        {
            "canonical_url": article.canonical_url,
            "author": article.author,
            "extracted_text": article.extracted_text,
            "notes": [text_dict(note) for note in notes],
            "messages": [text_dict(message) for message in messages],
            "draft": draft_dict(draft) if draft else None,
            "notion_save": notion_dict(notion) if notion else None,
        }
    )
    return detail


def patch_article(session: Session, article_id: int, fields: dict) -> dict:
    article = require_article(session, article_id)
    for name in ("opened", "skipped", "save_worthy", "share_worthy"):
        if name in fields:
            setattr(article, name, fields[name])
    if "preference" in fields:
        value = fields["preference"]
        if value is None:
            article.preference = None
            article.preference_at = None
        else:
            if isinstance(value, Preference):
                article.preference = value
            elif value in {member.value for member in Preference}:
                article.preference = Preference(value)
            else:
                raise ConfigError("preference must be useful, not_useful, or null.")
            article.preference_at = datetime.now(timezone.utc)
    session.commit()
    return article_detail(session, article.id)


def put_note(session: Session, article_id: int, body: str) -> dict:
    article = require_article(session, article_id)
    existing = session.scalars(
        select(Note).where(Note.article_id == article.id, Note.origin == Origin.user)
    ).all()
    for note in existing:
        session.delete(note)
    note = Note(article_id=article.id, body=body, origin=Origin.user)
    session.add(note)
    session.commit()
    session.refresh(note)
    return text_dict(note)


def list_messages(session: Session, article_id: int) -> list[dict]:
    article = require_article(session, article_id)
    rows = session.scalars(
        select(Message).where(Message.article_id == article.id).order_by(Message.id.asc())
    ).all()
    return [text_dict(row) for row in rows]


def add_message(session: Session, article_id: int, content: str) -> dict:
    if not content or not content.strip():
        raise ConfigError("Message content is empty.")
    article = require_article(session, article_id)
    prior = session.scalars(
        select(Message).where(Message.article_id == article.id).order_by(Message.id.asc())
    ).all()
    text = content.strip()
    session.add(Message(article_id=article.id, body=text, origin=Origin.user))
    session.commit()
    error = _assistant_reply(session, article, prior, text)
    return {"messages": list_messages(session, article.id), "error": error}


def summarize_article(session: Session, article_id: int) -> dict:
    article = require_article(session, article_id)
    settings = require_settings(session)
    _truncated = bound_source(article.extracted_text)[1]
    body = complete_chat(
        base_url=settings.ollama_base_url,
        api_key=settings.ollama_api_key,
        model=settings.ollama_model,
        messages=summary_messages(
            extracted_text=article.extracted_text,
            include_instructions=settings.include_instructions,
            skip_instructions=settings.skip_instructions,
            capture_status=enum_value(article.capture_status),
            truncated=_truncated,
        ),
    )
    row = Summary(article_id=article.id, body=body, origin=Origin.ai)
    session.add(row)
    session.commit()
    session.refresh(row)
    return text_dict(row)


def generate_draft(session: Session, article_id: int) -> dict:
    article = require_article(session, article_id)
    settings = require_settings(session)
    notes = _user_notes(session, article.id)
    _truncated = bound_source(article.extracted_text)[1]
    body = complete_chat(
        base_url=settings.ollama_base_url,
        api_key=settings.ollama_api_key,
        model=settings.ollama_model,
        messages=draft_messages(
            extracted_text=article.extracted_text,
            user_notes=notes,
            truncated=_truncated,
        ),
    )
    draft = session.scalar(
        select(Draft).where(Draft.article_id == article.id).order_by(Draft.id.desc())
    )
    if draft is None:
        draft = Draft(article_id=article.id, body=body, origin=Origin.ai)
        session.add(draft)
    else:
        draft.body = body
        draft.origin = Origin.ai
    session.commit()
    session.refresh(draft)
    return draft_dict(draft)


def update_draft(session: Session, article_id: int, body: str) -> dict:
    article = require_article(session, article_id)
    draft = session.scalar(
        select(Draft).where(Draft.article_id == article.id).order_by(Draft.id.desc())
    )
    if draft is None:
        draft = Draft(article_id=article.id, body=body, origin=Origin.user)
        session.add(draft)
    else:
        draft.body = body
        draft.origin = Origin.user
    session.commit()
    session.refresh(draft)
    return draft_dict(draft)


def save_notion(session: Session, article_id: int) -> dict:
    article = require_article(session, article_id)
    settings = require_settings(session)
    summary = session.scalar(
        select(Summary.body)
        .where(Summary.article_id == article.id)
        .order_by(Summary.id.desc())
    )
    notes = [
        note.body
        for note in session.scalars(
            select(Note)
            .where(Note.article_id == article.id, Note.origin == Origin.user)
            .order_by(Note.id.asc())
        ).all()
    ]
    outcome = save_page(
        token=settings.notion_token,
        database_id=settings.notion_database_id,
        title=article.title,
        body=compose_body(article.canonical_url, summary or "", notes),
    )
    row = NotionSave(
        article_id=article.id,
        body=outcome.body,
        origin=Origin.user,
        status=NotionSaveStatus(outcome.status),
        notion_url=outcome.notion_url,
        error_message=outcome.error_message,
    )
    session.add(row)
    session.commit()
    session.refresh(row)
    return notion_dict(row)


def require_article(session: Session, article_id: int) -> Article:
    article = session.get(Article, article_id)
    if article is None:
        raise NotFoundError("Article not found.")
    return article


def require_settings(session: Session) -> Settings:
    row = session.get(Settings, 1)
    if row is None:
        row = Settings(id=1)
        session.add(row)
        session.commit()
        session.refresh(row)
    return row


def _latest_summaries(session: Session, article_ids: list[int]) -> dict[int, str]:
    if not article_ids:
        return {}
    rows = session.scalars(
        select(Summary)
        .where(Summary.article_id.in_(article_ids))
        .order_by(Summary.id.desc())
    ).all()
    found: dict[int, str] = {}
    for row in rows:
        found.setdefault(row.article_id, row.body)
    return found


def _user_notes(session: Session, article_id: int) -> str:
    rows = session.scalars(
        select(Note)
        .where(Note.article_id == article_id, Note.origin == Origin.user)
        .order_by(Note.id.asc())
    ).all()
    return "\n\n".join(row.body for row in rows if row.body.strip())


def _assistant_reply(session: Session, article: Article, prior: list, content: str) -> str | None:
    try:
        settings = require_settings(session)
        _truncated = bound_source(article.extracted_text)[1]
        reply = complete_chat(
            base_url=settings.ollama_base_url,
            api_key=settings.ollama_api_key,
            model=settings.ollama_model,
            messages=chat_messages(
                extracted_text=article.extracted_text,
                capture_status=enum_value(article.capture_status),
                user_notes=_user_notes(session, article.id),
                history=_history(prior),
                new_content=content,
                truncated=_truncated,
            ),
        )
    except (ConfigError, UpstreamError) as exc:
        return str(exc)
    session.add(Message(article_id=article.id, body=reply, origin=Origin.ai))
    session.commit()
    return None


def _history(rows: list) -> list[dict[str, str]]:
    history = []
    for row in rows:
        role = "assistant" if enum_value(row.origin) == "ai" else "user"
        history.append({"role": role, "content": row.body})
    return history
