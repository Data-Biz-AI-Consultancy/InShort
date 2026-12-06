"""Publisher kind classification from feed URLs."""

from app.source_kind import classify_feed_url, kind_counts


def test_classify_known_hosts():
    assert classify_feed_url("https://nickvaliotti.substack.com/feed").id == "substack"
    assert classify_feed_url("https://foo.wordpress.com/feed").id == "wordpress"
    assert classify_feed_url("https://www.youtube.com/feeds/videos.xml?channel_id=x").id == (
        "youtube"
    )
    assert classify_feed_url("https://medium.com/feed/@someone").id == "medium"
    assert classify_feed_url("https://towardsdatascience.com/feed").id == "medium"
    assert classify_feed_url("https://example.beehiiv.com/feed").id == "beehiiv"
    assert classify_feed_url("https://blog.ghost.io/rss/").id == "ghost"


def test_classify_wordpress_feed_path():
    assert classify_feed_url("https://www.theengineeringmanager.com/feed/").id == "wordpress"


def test_classify_other():
    assert classify_feed_url("https://newsletter.eng-leadership.com/rss.xml").id == "other"
    assert classify_feed_url("").id == "other"


def test_kind_counts_includes_known_zeros_and_other():
    rows = kind_counts(
        [
            "https://a.substack.com/feed",
            "https://b.substack.com/feed",
            "https://odd.example.com/atom.xml",
        ]
    )
    by_id = {row["id"]: row for row in rows}
    assert by_id["substack"]["source_count"] == 2
    assert by_id["youtube"]["source_count"] == 0
    assert by_id["other"]["source_count"] == 1
    assert by_id["substack"]["label"] == "Substack"
