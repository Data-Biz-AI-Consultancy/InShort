"""App tables and enums are bound to the InShort schema."""

from unittest.mock import MagicMock

from app.db import ensure_article_rank_columns, ensure_preference_enum
from app.models import (
    APP_SCHEMA,
    Article,
    Base,
    Preference,
    Source,
    article_preference,
    ingest_status,
)


def test_app_schema_name():
    assert APP_SCHEMA == "InShort"
    assert Base.metadata.schema == "InShort"
    assert Source.__table__.schema == "InShort"
    assert Article.__table__.schema == "InShort"
    assert ingest_status.schema == "InShort"
    assert article_preference.schema == "InShort"


def test_preference_enum_has_gold_tier():
    assert Preference.gold.value == "gold"
    assert [member.value for member in Preference] == [
        "not_useful",
        "useful",
        "gold",
    ]


def test_ensure_preference_enum_adds_all_labels():
    connection = MagicMock()
    ensure_preference_enum(connection)
    sql = " ".join(
        str(call.args[0]) for call in connection.execute.call_args_list
    )
    assert 'ALTER TYPE "InShort".article_preference' in sql
    for value in ("not_useful", "useful", "gold"):
        assert f"ADD VALUE IF NOT EXISTS '{value}'" in sql
    assert connection.execute.call_count == len(Preference)


def test_ensure_article_rank_columns_idempotent():
    connection = MagicMock()
    ensure_article_rank_columns(connection)
    sql = " ".join(str(call.args[0]) for call in connection.execute.call_args_list)
    assert "ai_score" in sql
    assert "ai_scored_at" in sql
    assert "ADD COLUMN IF NOT EXISTS" in sql
    assert connection.execute.call_count == 2
