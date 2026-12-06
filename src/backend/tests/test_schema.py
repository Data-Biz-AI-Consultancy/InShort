"""App tables and enums are bound to the InShort schema."""

from app.models import APP_SCHEMA, Article, Base, Source, ingest_status


def test_app_schema_name():
    assert APP_SCHEMA == "InShort"
    assert Base.metadata.schema == "InShort"
    assert Source.__table__.schema == "InShort"
    assert Article.__table__.schema == "InShort"
    assert ingest_status.schema == "InShort"
