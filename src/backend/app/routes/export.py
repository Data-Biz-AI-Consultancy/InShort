"""One JSON document of stored reading data. Settings secrets are not included."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.export_data import (
    article_row,
    assemble_export,
    draft_row,
    notion_row,
    source_row,
    text_row,
)
from app.models import Article, Draft, Message, Note, NotionSave, Source, Summary

router = APIRouter(prefix="/api", tags=["export"])


@router.get("/export")
def export_json(session: Session = Depends(get_session)) -> dict:
    return assemble_export(
        sources=[
            source_row(row)
            for row in session.scalars(select(Source).order_by(Source.id)).all()
        ],
        articles=[
            article_row(row)
            for row in session.scalars(select(Article).order_by(Article.id)).all()
        ],
        summaries=[
            text_row(row)
            for row in session.scalars(select(Summary).order_by(Summary.id)).all()
        ],
        notes=[
            text_row(row) for row in session.scalars(select(Note).order_by(Note.id)).all()
        ],
        messages=[
            text_row(row)
            for row in session.scalars(select(Message).order_by(Message.id)).all()
        ],
        drafts=[
            draft_row(row)
            for row in session.scalars(select(Draft).order_by(Draft.id)).all()
        ],
        notion_saves=[
            notion_row(row)
            for row in session.scalars(select(NotionSave).order_by(NotionSave.id)).all()
        ],
    )
