"""Export sources and articles."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.export_data import article_row, assemble_export, source_row
from app.models import Article, Source

router = APIRouter(prefix="/api/export", tags=["export"])


@router.get("")
def export_all(session: Session = Depends(get_session)) -> dict:
    sources = session.scalars(select(Source).order_by(Source.id)).all()
    articles = session.scalars(select(Article).order_by(Article.id)).all()
    return assemble_export(
        sources=[source_row(source) for source in sources],
        articles=[article_row(article) for article in articles],
    )
