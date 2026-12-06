/** JSON shapes the UI expects from the InShort sources/articles API. */

export type CaptureStatus = "full" | "partial" | "failed";

export type SourcePriority = "high" | "normal";

export type IngestStatus = "pending" | "fetching" | "ready" | "failed";

export type Preference = "noise" | "signal" | "gold";

export type PreferenceFilter = Preference | "none";

export type ArticleListItem = {
  id: number;
  title: string;
  source_name: string | null;
  published_at: string | null;
  capture_status: CaptureStatus;
  capture_note: string;
  priority: SourcePriority | null;
  opened: boolean;
  skipped: boolean;
  save_worthy: boolean;
  share_worthy: boolean;
  preference: Preference | null;
  preference_at: string | null;
  ai_score: number | null;
  ai_scored_at: string | null;
  source_quality: number;
  rank_score: number;
};

export type ArticleDetail = ArticleListItem & {
  canonical_url: string;
  author: string | null;
  extracted_text: string;
};

export type Source = {
  id: number;
  name: string;
  feed_url: string;
  priority: SourcePriority;
  enabled: boolean;
  ingest_status: IngestStatus;
  last_fetch_at: string | null;
  freshness_note: string;
};

export type SourceCreate = {
  name: string;
  feed_url: string;
  priority?: SourcePriority;
  enabled?: boolean;
};

export type SourcePatch = {
  name?: string;
  priority?: SourcePriority;
  enabled?: boolean;
};

export type SourceStats = {
  source_id: number | null;
  name: string | null;
  total_articles: number;
  signal_count: number;
  noise_count: number;
  gold_count: number;
  signal_ratio: number;
  quality: number;
};

export type VaultStats = {
  total_articles: number;
  signal_pct: number;
  noise_pct: number;
  gold_count: number;
  gold_pct: number;
  sources: SourceStats[];
};

export type SourceKindStat = {
  id: string;
  label: string;
  source_count: number;
};

export type VaultOverview = {
  sources_total: number;
  sources_enabled: number;
  source_kinds: SourceKindStat[];
  to_review: number;
  stale_after_days: number;
  total_articles: number;
  processed_count: number;
  processed_pct: number;
  read_count: number;
  read_pct: number;
  signal_count: number;
  noise_count: number;
  gold_count: number;
  stale_count: number;
  signal_pct: number;
  noise_pct: number;
  gold_pct: number;
  stale_pct: number;
};

export type BulkPreferResult = {
  updated: number;
};

export type TriageSummaryResult = {
  summary: string;
  article_ids: number[];
  model: string;
  article_count: number;
};

/** POST /api/ollama/test — credential probe result (key never echoed). */
export type OllamaKeyTestResult = {
  ok: boolean;
  message: string;
};

export type ExportPayload = {
  sources: unknown[];
  articles: unknown[];
};

/** Minted agent Bearer key metadata (plaintext never listed). */
export type ApiKey = {
  id: number;
  name: string;
  prefix: string;
  created_at: string;
  revoked_at: string | null;
};

/** POST /api/api-keys or …/rotate response — full token only on that response. */
export type ApiKeyCreated = ApiKey & {
  token: string;
};