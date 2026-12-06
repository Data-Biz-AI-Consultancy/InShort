import { describe, expect, it } from "vitest";
import {
  articleDetail,
  articleList,
  bulkPreferResult,
  captureStatus,
  errorMessage,
  exportPayload,
  preference,
  sourceItem,
  sourceList,
  sourcesBusy,
  vaultOverview,
  vaultStats,
} from "@/lib/normalize";

describe("preference / captureStatus", () => {
  it("accepts known preference values and rejects others", () => {
    expect(preference("gold")).toBe("gold");
    expect(preference("signal")).toBe("signal");
    expect(preference("noise")).toBe("noise");
    expect(preference("none")).toBeNull();
    expect(preference(null)).toBeNull();
  });

  it("defaults unknown capture status to failed", () => {
    expect(captureStatus("full")).toBe("full");
    expect(captureStatus("weird")).toBe("failed");
  });
});

describe("articleList / articleDetail", () => {
  it("normalizes array and wrapped article payloads", () => {
    const rows = articleList([
      { id: "7", title: "Hello", capture_status: "partial", preference: "signal" },
      { id: "nope" },
    ]);
    expect(rows).toHaveLength(1);
    expect(rows[0]).toMatchObject({
      id: 7,
      title: "Hello",
      capture_status: "partial",
      preference: "signal",
    });

    const wrapped = articleList({
      articles: [{ id: 1, title: "Wrapped", opened: true }],
    });
    expect(wrapped[0]?.opened).toBe(true);
  });

  it("builds article detail and unwraps nested article", () => {
    const detail = articleDetail({
      article: {
        id: 3,
        title: "Nested",
        canonical_url: "https://example.com/a",
        author: "Ada",
        extracted_text: "body",
      },
    });
    expect(detail).toMatchObject({
      id: 3,
      title: "Nested",
      canonical_url: "https://example.com/a",
      author: "Ada",
      extracted_text: "body",
    });
  });

  it("throws when article id is missing", () => {
    expect(() => articleDetail({ title: "no id" })).toThrow(/id/i);
  });
});

describe("sourceItem / sourceList", () => {
  it("fills source defaults and filters invalid rows", () => {
    expect(sourceItem(null)).toBeNull();
    expect(
      sourceItem({
        id: 2,
        name: "Feed",
        feed_url: "https://example.com/feed",
        enabled: false,
      }),
    ).toMatchObject({
      id: 2,
      priority: "normal",
      enabled: false,
      ingest_status: "pending",
    });

    expect(
      sourceList({
        sources: [{ id: 1, name: "A", feed_url: "https://a.example/feed" }, { name: "bad" }],
      }),
    ).toHaveLength(1);
  });
});

describe("vaultStats / vaultOverview / bulkPreferResult / exportPayload", () => {
  it("normalizes stats and helpers", () => {
    expect(vaultStats(null)).toEqual({
      total_articles: 0,
      signal_pct: 0,
      noise_pct: 0,
      gold_count: 0,
      gold_pct: 0,
      sources: [],
    });
    expect(
      vaultStats({
        total_articles: 10,
        signal_pct: 40,
        noise_pct: 20,
        sources: [{ source_id: 1, name: "A", total_articles: 10, signal_count: 4 }],
      }).sources[0],
    ).toMatchObject({ source_id: 1, noise_count: 0, signal_ratio: 0 });

    expect(
      vaultOverview({
        sources_total: 8,
        sources_enabled: 7,
        to_review: 12,
        total_articles: 50,
        signal_count: 20,
        noise_count: 10,
        gold_count: 8,
        signal_pct: 40,
        noise_pct: 20,
        gold_pct: 16,
        source_kinds: [{ id: "substack", label: "Substack", source_count: 5 }],
        stale_count: 3,
        stale_pct: 6,
        stale_after_days: 14,
      }),
    ).toMatchObject({
      sources_enabled: 7,
      to_review: 12,
      stale_count: 3,
      source_kinds: [{ id: "substack", source_count: 5 }],
    });

    expect(bulkPreferResult({ updated: 3 })).toEqual({ updated: 3 });
    expect(bulkPreferResult({})).toEqual({ updated: 0 });
    expect(exportPayload({ sources: [1], articles: [2] })).toEqual({
      sources: [1],
      articles: [2],
    });
  });
});

describe("sourcesBusy / errorMessage", () => {
  it("detects pending or fetching enabled sources", () => {
    expect(
      sourcesBusy([
        {
          id: 1,
          name: "A",
          feed_url: "https://a.example/feed",
          priority: "normal",
          enabled: true,
          ingest_status: "fetching",
          last_fetch_at: null,
          freshness_note: "",
        },
      ]),
    ).toBe(true);
    expect(
      sourcesBusy([
        {
          id: 1,
          name: "A",
          feed_url: "https://a.example/feed",
          priority: "normal",
          enabled: false,
          ingest_status: "pending",
          last_fetch_at: null,
          freshness_note: "",
        },
      ]),
    ).toBe(false);
  });

  it("reads Error messages with a fallback", () => {
    expect(errorMessage(new Error("boom"), "fallback")).toBe("boom");
    expect(errorMessage("nope", "fallback")).toBe("fallback");
  });
});
