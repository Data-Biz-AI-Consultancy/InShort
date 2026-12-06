"""Export keeps user notes off the source text."""

from types import SimpleNamespace

from app.export_data import article_row, assemble_export, text_row


def test_export_user_notes_stay_distinct_from_source_text():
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
    note = SimpleNamespace(
        id=3,
        article_id=1,
        body="I would not cite this without the paid-cohort limit.",
        origin="user",
        created_at=None,
    )
    summary = SimpleNamespace(
        id=2,
        article_id=1,
        body="Summary: the result was limited to the paid cohort.",
        origin="ai",
        created_at=None,
    )
    document = assemble_export(
        sources=[],
        articles=[article_row(article)],
        summaries=[text_row(summary)],
        notes=[text_row(note)],
        messages=[],
        drafts=[],
        notion_saves=[],
    )
    assert document["notes"][0]["origin"] == "user"
    assert document["notes"][0]["body"] == note.body
    assert document["articles"][0]["extracted_text"] == article.extracted_text
    assert note.body not in document["articles"][0]["extracted_text"]
    assert document["summaries"][0]["origin"] == "ai"
    assert document["summaries"][0]["body"] != note.body
    assert set(document) == {
        "sources",
        "articles",
        "summaries",
        "notes",
        "messages",
        "drafts",
        "notion_saves",
    }
