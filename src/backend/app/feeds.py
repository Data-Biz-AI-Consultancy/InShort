"""Verified RSS seeds. Refresh is the only thing that fetches them."""

from dataclasses import dataclass

from app.models import SourcePriority


@dataclass(frozen=True)
class SeedSource:
    name: str
    feed_url: str
    priority: SourcePriority
    roundup: bool = False


# Checked on 2026-11-11. Each feed returned items. Code Like a Girl is the
# Substack publication, not the Medium feed, so the queue is not doubled.
# Data Berlin is a roundup: store the newsletter text and do not fetch links
# inside it. LinkedIn and the Ray Dalio Substack are not seeded.
SEED_SOURCES: tuple[SeedSource, ...] = (
    SeedSource(
        "Datapreneur",
        "https://nickvaliotti.substack.com/feed",
        SourcePriority.high,
    ),
    SeedSource(
        "Hipster Data Stack",
        "https://hipsterdatastack.substack.com/feed",
        SourcePriority.normal,
    ),
    SeedSource(
        "Andrew Chen",
        "https://andrewchen.substack.com/feed",
        SourcePriority.normal,
    ),
    SeedSource(
        "Thriving in Engineering",
        "https://thrivinginengineering.substack.com/feed",
        SourcePriority.normal,
    ),
    SeedSource(
        "The Engineering Manager",
        "https://www.theengineeringmanager.com/feed/",
        SourcePriority.normal,
    ),
    SeedSource(
        "Code Like a Girl",
        "https://codelikeagirl.substack.com/feed",
        SourcePriority.normal,
    ),
    SeedSource(
        "Data Berlin",
        "https://databerlin.substack.com/feed",
        SourcePriority.normal,
        roundup=True,
    ),
    SeedSource(
        "Engineering Leadership",
        "https://newsletter.eng-leadership.com/feed",
        SourcePriority.normal,
    ),
    SeedSource(
        "Towards Data Science",
        "https://towardsdatascience.com/feed",
        SourcePriority.normal,
    ),
)

ROUNDUP_FEED_URLS = frozenset(
    seed.feed_url for seed in SEED_SOURCES if seed.roundup
)
