# Horizon as InShort inspiration

Horizon is the product-direction study for InShort. The maintained upstream is [Thysrael/Horizon](https://github.com/Thysrael/Horizon) (MIT). Org architecture records this as a proposed study in [codice RFC 0006](https://github.com/Data-Biz-AI-Consultancy/codice/blob/main/rfc/0006-inshort-horizon-reference.md) and leaves the implementation base open in [OD-17](https://github.com/Data-Biz-AI-Consultancy/codice/blob/main/docs/open-decisions.md).

This page documents a 2026-12-30 local evaluation. It does not change the current InShort runtime.

## What Horizon does

Horizon is a batch AI news radar, not a long-running reader. One JSON config names sources, models, thresholds, and delivery. Editorial rules live in processing profiles. A run:

1. Fetches configured sources such as Hacker News, RSS, Reddit, and Telegram
2. Merges the same URL across sources
3. Scores and filters items with an LLM
4. Enriches kept items with background and community discussion
5. Writes a daily Markdown briefing and exits

That loop is a useful briefing machine. It is a scheduled CLI digest with files under `data/`, not a persistent reading queue.

## Local evaluation

A local [Thysrael/Horizon](https://github.com/Thysrael/Horizon) checkout generated a one-day English briefing from Hacker News plus newsletter and blog RSS feeds, scored with Ollama Cloud `gemma4:31b`. The run completed and produced ranked stories with summaries, background, and discussion notes.

The owner reviewed that instance and said it does not work the way they like. Horizon is still good inspiration. Current InShort is a persistent agent-first queue: Postgres sources and articles, preference triage, HTTP/CLI for Hermes, and an optional UI. The likely next step is to fork Horizon or use it as the base to build InShort on. That choice stays open.

## What to borrow later

Useful Horizon patterns if a later InShort change expands product scope:

- One source config that can grow past newsletter RSS
- Cross-source story merge before ranking
- Explicit 0-10 scoring with a keep threshold
- Per-item background and discussion, not only a feed excerpt
- A briefing as the operator-facing output

## What stays locked

Until [OD-17](https://github.com/Data-Biz-AI-Consultancy/codice/blob/main/docs/open-decisions.md) closes:

- Keep the current schema: `sources`, `articles`, `api_keys`
- Keep agent-first HTTP, preference triage, and the optional UI
- Keep publish-only GHCR images ([ADR 0010](https://github.com/Data-Biz-AI-Consultancy/codice/blob/main/adr/0010-inshort-publish-and-regia-host.md))
- Do not add Horizon sources or live ingest scoring in this prototype

## Open choice

[OD-17](https://github.com/Data-Biz-AI-Consultancy/codice/blob/main/docs/open-decisions.md) asks what InShort should use as its implementation base:

- fork Horizon and rebuild the InShort contract on that fork
- use Horizon as the base and build InShort on top of it
- keep this codebase and borrow Horizon patterns
- vendor selected Horizon pipeline stages into this repo

The 2026-12-30 evaluation treats Horizon as inspiration and a candidate base. InShort image names stay `ghcr.io/data-biz-ai-consultancy/inshort` and `inshort-web` until [OD-17](https://github.com/Data-Biz-AI-Consultancy/codice/blob/main/docs/open-decisions.md) closes.
