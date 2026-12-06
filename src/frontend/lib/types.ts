/** JSON shapes the UI expects from the InShort sources/articles API. */

export type CaptureStatus = "full" | "partial" | "failed";

export type SourcePriority = "high" | "normal";

export type IngestStatus = "pending" | "fetching" | "ready" | "failed";

export type Preference = "not_useful" | "useful" | "gold";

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
  useful_count: number;
  not_useful_count: number;
  gold_count: number;
  signal_ratio: number;
  quality: number;
};

export type VaultStats = {
  total_articles: number;
  useful_pct: number;
  not_useful_pct: number;
  gold_count: number;
  gold_pct: number;
  sources: SourceStats[];
};

export type BulkPreferResult = {
  updated: number;
};

export type ExportPayload = {
  sources: unknown[];
  articles: unknown[];
};
