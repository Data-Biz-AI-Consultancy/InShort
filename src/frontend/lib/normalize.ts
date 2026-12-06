import type {
  ApiKey,
  ApiKeyCreated,
  ArticleDetail,
  ArticleListItem,
  BulkPreferResult,
  CaptureStatus,
  ExportPayload,
  IngestStatus,
  Preference,
  Source,
  SourcePriority,
  SourceStats,
  VaultOverview,
  VaultStats,
} from "@/lib/types";

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function numericId(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value === "string" && /^\d+$/.test(value)) return Number(value);
  return null;
}

export function captureStatus(value: unknown): CaptureStatus {
  if (value === "full" || value === "partial" || value === "failed") return value;
  return "failed";
}

function priority(value: unknown): SourcePriority | null {
  if (value === "high" || value === "normal") return value;
  return null;
}

function ingestStatus(value: unknown): IngestStatus {
  if (value === "pending" || value === "fetching" || value === "ready" || value === "failed") {
    return value;
  }
  return "pending";
}

export function preference(value: unknown): Preference | null {
  if (value === "noise" || value === "signal" || value === "gold") return value;
  return null;
}

function unwrapRecord(data: unknown): Record<string, unknown> | null {
  if (!isRecord(data)) return null;
  if (isRecord(data.article)) return data.article;
  return data;
}

function articleListItem(data: unknown): ArticleListItem | null {
  const record = unwrapRecord(data);
  const id = record ? numericId(record.id) : null;
  if (!record || id == null) return null;
  return {
    id,
    title: typeof record.title === "string" ? record.title : "",
    source_name: typeof record.source_name === "string" ? record.source_name : null,
    published_at: typeof record.published_at === "string" ? record.published_at : null,
    capture_status: captureStatus(record.capture_status),
    capture_note: typeof record.capture_note === "string" ? record.capture_note : "",
    priority: priority(record.priority),
    opened: record.opened === true,
    skipped: record.skipped === true,
    save_worthy: record.save_worthy === true,
    share_worthy: record.share_worthy === true,
    preference: preference(record.preference),
    preference_at: typeof record.preference_at === "string" ? record.preference_at : null,
    ai_score: typeof record.ai_score === "number" ? record.ai_score : null,
    ai_scored_at: typeof record.ai_scored_at === "string" ? record.ai_scored_at : null,
    source_quality: typeof record.source_quality === "number" ? record.source_quality : 0.5,
    rank_score: typeof record.rank_score === "number" ? record.rank_score : 0.5,
  };
}

export function articleList(data: unknown): ArticleListItem[] {
  const rows = Array.isArray(data)
    ? data
    : isRecord(data) && Array.isArray(data.articles)
      ? data.articles
      : [];
  return rows.flatMap((row) => {
    const item = articleListItem(row);
    return item ? [item] : [];
  });
}

export function articleDetail(data: unknown): ArticleDetail {
  const listItem = articleListItem(data);
  if (!listItem) throw new Error("Article response did not include an id");
  const record = unwrapRecord(data) ?? {};
  return {
    ...listItem,
    canonical_url: typeof record.canonical_url === "string" ? record.canonical_url : "",
    author: typeof record.author === "string" ? record.author : null,
    extracted_text: typeof record.extracted_text === "string" ? record.extracted_text : "",
  };
}

export function sourceItem(data: unknown): Source | null {
  if (!isRecord(data)) return null;
  const id = numericId(data.id);
  if (id == null) return null;
  return {
    id,
    name: typeof data.name === "string" ? data.name : "",
    feed_url: typeof data.feed_url === "string" ? data.feed_url : "",
    priority: priority(data.priority) ?? "normal",
    enabled: data.enabled !== false,
    ingest_status: ingestStatus(data.ingest_status),
    last_fetch_at: typeof data.last_fetch_at === "string" ? data.last_fetch_at : null,
    freshness_note: typeof data.freshness_note === "string" ? data.freshness_note : "",
  };
}

export function sourceList(data: unknown): Source[] {
  const rows = Array.isArray(data)
    ? data
    : isRecord(data) && Array.isArray(data.sources)
      ? data.sources
      : [];
  return rows.flatMap((row) => {
    const item = sourceItem(row);
    return item ? [item] : [];
  });
}

function sourceStats(data: unknown): SourceStats | null {
  if (!isRecord(data)) return null;
  return {
    source_id: numericId(data.source_id),
    name: typeof data.name === "string" ? data.name : null,
    total_articles: typeof data.total_articles === "number" ? data.total_articles : 0,
    signal_count: typeof data.signal_count === "number" ? data.signal_count : 0,
    noise_count: typeof data.noise_count === "number" ? data.noise_count : 0,
    gold_count: typeof data.gold_count === "number" ? data.gold_count : 0,
    signal_ratio: typeof data.signal_ratio === "number" ? data.signal_ratio : 0,
    quality: typeof data.quality === "number" ? data.quality : 0.5,
  };
}

export function vaultStats(data: unknown): VaultStats {
  if (!isRecord(data)) {
    return {
      total_articles: 0,
      signal_pct: 0,
      noise_pct: 0,
      gold_count: 0,
      gold_pct: 0,
      sources: [],
    };
  }
  const sources = Array.isArray(data.sources)
    ? data.sources.flatMap((row) => {
        const item = sourceStats(row);
        return item ? [item] : [];
      })
    : [];
  return {
    total_articles: typeof data.total_articles === "number" ? data.total_articles : 0,
    signal_pct: typeof data.signal_pct === "number" ? data.signal_pct : 0,
    noise_pct: typeof data.noise_pct === "number" ? data.noise_pct : 0,
    gold_count: typeof data.gold_count === "number" ? data.gold_count : 0,
    gold_pct: typeof data.gold_pct === "number" ? data.gold_pct : 0,
    sources,
  };
}

export function vaultOverview(data: unknown): VaultOverview {
  if (!isRecord(data)) {
    return {
      sources_total: 0,
      sources_enabled: 0,
      source_kinds: [],
      to_review: 0,
      stale_after_days: 14,
      total_articles: 0,
      processed_count: 0,
      processed_pct: 0,
      read_count: 0,
      read_pct: 0,
      signal_count: 0,
      noise_count: 0,
      gold_count: 0,
      stale_count: 0,
      signal_pct: 0,
      noise_pct: 0,
      gold_pct: 0,
      stale_pct: 0,
    };
  }
  const source_kinds = Array.isArray(data.source_kinds)
    ? data.source_kinds.flatMap((row) => {
        if (!isRecord(row) || typeof row.id !== "string" || typeof row.label !== "string") {
          return [];
        }
        return [
          {
            id: row.id,
            label: row.label,
            source_count: typeof row.source_count === "number" ? row.source_count : 0,
          },
        ];
      })
    : [];
  return {
    sources_total: typeof data.sources_total === "number" ? data.sources_total : 0,
    sources_enabled: typeof data.sources_enabled === "number" ? data.sources_enabled : 0,
    source_kinds,
    to_review: typeof data.to_review === "number" ? data.to_review : 0,
    stale_after_days:
      typeof data.stale_after_days === "number" ? data.stale_after_days : 14,
    total_articles: typeof data.total_articles === "number" ? data.total_articles : 0,
    processed_count: typeof data.processed_count === "number" ? data.processed_count : 0,
    processed_pct: typeof data.processed_pct === "number" ? data.processed_pct : 0,
    read_count: typeof data.read_count === "number" ? data.read_count : 0,
    read_pct: typeof data.read_pct === "number" ? data.read_pct : 0,
    signal_count: typeof data.signal_count === "number" ? data.signal_count : 0,
    noise_count: typeof data.noise_count === "number" ? data.noise_count : 0,
    gold_count: typeof data.gold_count === "number" ? data.gold_count : 0,
    stale_count: typeof data.stale_count === "number" ? data.stale_count : 0,
    signal_pct: typeof data.signal_pct === "number" ? data.signal_pct : 0,
    noise_pct: typeof data.noise_pct === "number" ? data.noise_pct : 0,
    gold_pct: typeof data.gold_pct === "number" ? data.gold_pct : 0,
    stale_pct: typeof data.stale_pct === "number" ? data.stale_pct : 0,
  };
}

export function bulkPreferResult(data: unknown): BulkPreferResult {
  if (isRecord(data) && typeof data.updated === "number") {
    return { updated: data.updated };
  }
  return { updated: 0 };
}

export function exportPayload(data: unknown): ExportPayload {
  if (!isRecord(data)) return { sources: [], articles: [] };
  return {
    sources: Array.isArray(data.sources) ? data.sources : [],
    articles: Array.isArray(data.articles) ? data.articles : [],
  };
}

export function apiKeyItem(data: unknown): ApiKey | null {
  if (!isRecord(data)) return null;
  const id = numericId(data.id);
  if (id == null) return null;
  return {
    id,
    name: typeof data.name === "string" ? data.name : "agent",
    prefix: typeof data.prefix === "string" ? data.prefix : "",
    created_at: typeof data.created_at === "string" ? data.created_at : "",
    revoked_at: typeof data.revoked_at === "string" ? data.revoked_at : null,
  };
}

export function apiKeyList(data: unknown): ApiKey[] {
  const rows = Array.isArray(data) ? data : [];
  return rows.map(apiKeyItem).filter((row): row is ApiKey => row != null);
}

export function apiKeyCreated(data: unknown): ApiKeyCreated | null {
  const item = apiKeyItem(data);
  if (!item || !isRecord(data) || typeof data.token !== "string" || !data.token) {
    return null;
  }
  return { ...item, token: data.token };
}

export function sourcesBusy(sources: Source[]): boolean {
  return sources.some(
    (source) =>
      source.enabled &&
      (source.ingest_status === "pending" || source.ingest_status === "fetching"),
  );
}

export function errorMessage(error: unknown, fallback: string): string {
  return error instanceof Error && error.message ? error.message : fallback;
}
