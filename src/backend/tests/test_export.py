"""Export contains only sources and articles."""

from types import SimpleNamespace

from app.export_data import article_row, assemble_export


def test_export_is_sources_and_articles_only():
    article = SimpleNamespace(
        id=1,
        source_id=None,
        canonical_url="https://example.com/post",
        title="Cohort result",
        author=None,
        published_at=None,
        extracted_text="The result held only for the paid cohort.",
        capture_status="full",
        capture_note="",
        opened=False,
        skipped=False,
        save_worthy=True,
        share_worthy=False,
        preference=None,
        preference_at=None,
    )
    document = assemble_export(
        sources=[],
        articles=[article_row(article)],
    )
    assert set(document) == {"sources", "articles"}
    assert document["articles"][0]["extracted_text"] == article.extracted_text
