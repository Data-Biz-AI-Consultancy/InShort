import {
  EMPTY_SETTINGS,
  type ArticleDetail,
  type ArticleListItem,
  type CaptureStatus,
  type ChatMessage,
  type NotionResult,
  type SettingsValues,
  type SourcePriority,
  type SourceRef,
  type TextOrigin,
  type TextRecord,
  type TriageFlags,
} from "@/lib/types";

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

export function captureStatus(value: unknown): CaptureStatus {
  if (value === "full" || value === "partial" || value === "failed") return value;
  return "failed";
}

function priority(value: unknown): SourcePriority {
  return value === "high" ? "high" : "normal";
}

function origin(value: unknown): TextOrigin | undefined {
  if (value === "source" || value === "ai" || value === "user") return value;
  return undefined;
}

function textRecord(value: unknown): TextRecord | null {
  if (typeof value === "string") {
    const body = value.trim();
    return body ? { body } : null;
  }
  if (!isRecord(value)) return null;
  const raw = value.body ?? value.text ?? value.content ?? value.tldr;
  if (typeof raw !== "string" || !raw.trim()) return null;
  return {
    id: typeof value.id === "number" ? value.id : undefined,
    body: raw,
    origin: origin(value.origin),
    created_at: typeof value.created_at === "string" ? value.created_at : undefined,
    updated_at: typeof value.updated_at === "string" ? value.updated_at : undefined,
  };
}

function latestText(value: unknown): TextRecord | null {
  if (!Array.isArray(value)) return textRecord(value);
  let best: TextRecord | null = null;
  let bestRank = Number.NEGATIVE_INFINITY;
  value.forEach((item, index) => {
    const text = textRecord(item);
    if (!text) return;
    const parsed = text.created_at ? Date.parse(text.created_at) : Number.NaN;
    const rank = Number.isNaN(parsed) ? index : parsed;
    if (!best || rank >= bestRank) {
      best = text;
      bestRank = rank;
    }
  });
  return best;
}

function sourceRef(record: Record<string, unknown>): SourceRef | null {
  if (isRecord(record.source)) {
    const source = record.source;
    const name = typeof source.name === "string" ? source.name.trim() : "";
    if (!name && source.priority == null) return null;
    return {
      id: typeof source.id === "number" ? source.id : 0,
      name: name || "Source",
      priority: priority(source.priority),
    };
  }
  const name = typeof record.source_name === "string" ? record.source_name.trim() : "";
  const rawPriority = record.source_priority ?? record.priority;
  if (name || rawPriority === "high" || rawPriority === "normal") {
    return {
      id: typeof record.source_id === "number" ? record.source_id : 0,
      name: name || "Source",
      priority: priority(rawPriority),
    };
  }
  return null;
}

function flags(record: Record<string, unknown>): TriageFlags {
  return {
    opened: record.opened === true,
    skipped: record.skipped === true,
    save_worthy: record.save_worthy === true,
    share_worthy: record.share_worthy === true,
  };
}

export function unwrapRecord(data: unknown): Record<string, unknown> | null {
  if (!isRecord(data)) return null;
  if (isRecord(data.article)) return data.article;
  return data;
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

function numericId(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value === "string" && /^\d+$/.test(value)) return Number(value);
  return null;
}

function articleListItem(data: unknown): ArticleListItem | null {
  const record = unwrapRecord(data);
  const id = record ? numericId(record.id) : null;
  if (!record || id == null) return null;
  return {
    id,
    title: typeof record.title === "string" ? record.title : "",
    canonical_url: typeof record.canonical_url === "string" ? record.canonical_url : "",
    author: typeof record.author === "string" ? record.author : null,
    published_at: typeof record.published_at === "string" ? record.published_at : null,
    source: sourceRef(record),
    capture_status: captureStatus(record.capture_status),
    capture_note: typeof record.capture_note === "string" ? record.capture_note : "",
    summary: latestText(record.summary ?? record.latest_summary ?? record.tldr),
    ...flags(record),
  };
}

export function articleDetail(data: unknown): ArticleDetail {
  const listItem = articleListItem(data);
  if (!listItem) throw new Error("Article response did not include an id");
  const record = unwrapRecord(data) ?? {};
  return {
    ...listItem,
    extracted_text: typeof record.extracted_text === "string" ? record.extracted_text : "",
    note: latestText(record.note ?? record.notes),
    draft: latestText(record.draft),
  };
}

export function textFromResponse(data: unknown, nestedKey: "summary" | "draft" | "note"): TextRecord {
  const record = unwrapRecord(data);
  if (!record) {
    const direct = textRecord(data);
    if (!direct) throw new Error("Response did not include text");
    return direct;
  }
  const preferred = textRecord(
    nestedKey === "summary" ? (record.summary ?? record.latest_summary ?? record.tldr) : record[nestedKey],
  );
  if (preferred) return preferred;
  if (typeof record.extracted_text === "string" || "capture_status" in record) {
    throw new Error("Response did not include text");
  }
  const direct = textRecord(record);
  if (!direct) throw new Error("Response did not include text");
  return direct;
}

export function chatMessages(data: unknown): ChatMessage[] {
  const rows = Array.isArray(data)
    ? data
    : isRecord(data) && Array.isArray(data.messages)
      ? data.messages
      : [];
  const messages = rows.flatMap((row, index) => {
    const text = textRecord(row);
    if (!text || !isRecord(row)) return [];
    return [
      {
        id: typeof row.id === "number" ? row.id : index,
        body: text.body,
        origin: text.origin ?? "ai",
        created_at: text.created_at ?? "",
      },
    ];
  });
  return messages.sort((left, right) => {
    const leftTime = Date.parse(left.created_at);
    const rightTime = Date.parse(right.created_at);
    if (Number.isNaN(leftTime) || Number.isNaN(rightTime)) return 0;
    return leftTime - rightTime;
  });
}

export function notionResult(data: unknown): NotionResult {
  const record = unwrapRecord(data);
  const nested = record && isRecord(record.notion_save) ? record.notion_save : record;
  const url = nested?.notion_url ?? nested?.url;
  const notionUrl = typeof url === "string" && url.trim() ? url : null;
  const rawError = nested?.error_message ?? nested?.error ?? nested?.detail;
  const errorMessage = typeof rawError === "string" && rawError.trim() ? rawError : null;
  if (nested?.status === "success" && notionUrl) {
    return { status: "success", notion_url: notionUrl, error_message: null };
  }
  return {
    status: "failed",
    notion_url: null,
    error_message: errorMessage ?? "Notion save failed",
  };
}

export function settingsValues(
  data: unknown,
  fallback: SettingsValues = EMPTY_SETTINGS,
): SettingsValues {
  const record = unwrapRecord(data);
  const nested = record && isRecord(record.settings) ? record.settings : record;
  const read = (key: keyof SettingsValues): string => {
    const value = nested?.[key];
    return typeof value === "string" ? value : fallback[key];
  };
  return {
    ollama_base_url: read("ollama_base_url"),
    ollama_api_key: read("ollama_api_key"),
    ollama_model: read("ollama_model"),
    include_instructions: read("include_instructions"),
    skip_instructions: read("skip_instructions"),
    notion_token: read("notion_token"),
    notion_database_id: read("notion_database_id"),
  };
}

export function triagePatch(data: unknown, sent: Partial<TriageFlags>): Partial<TriageFlags> {
  const record = unwrapRecord(data) ?? {};
  const result: Partial<TriageFlags> = { ...sent };
  const keys = ["opened", "skipped", "save_worthy", "share_worthy"] as const;
  for (const key of keys) {
    if (typeof record[key] === "boolean") result[key] = record[key];
  }
  return result;
}

export function sortQueue(articles: ArticleListItem[]): ArticleListItem[] {
  return [...articles].sort((left, right) => {
    const leftRank = left.source?.priority === "high" ? 0 : 1;
    const rightRank = right.source?.priority === "high" ? 0 : 1;
    if (leftRank !== rightRank) return leftRank - rightRank;
    const leftTime = left.published_at ? Date.parse(left.published_at) : 0;
    const rightTime = right.published_at ? Date.parse(right.published_at) : 0;
    const leftStamp = Number.isNaN(leftTime) ? 0 : leftTime;
    const rightStamp = Number.isNaN(rightTime) ? 0 : rightTime;
    return rightStamp - leftStamp;
  });
}

export function refreshSummary(data: unknown): string {
  if (!isRecord(data)) return "Feeds refreshed";
  if (typeof data.message === "string" && data.message.trim()) return data.message;
  if (Array.isArray(data.results)) {
    const added = data.results.reduce((sum, row) => {
      if (!isRecord(row) || typeof row.items_added !== "number") return sum;
      return sum + row.items_added;
    }, 0);
    return `${data.results.length} sources checked, ${added} articles added`;
  }
  const checked = data.sources_checked ?? data.sources;
  const added = data.articles_added ?? data.added ?? data.created;
  const parts: string[] = [];
  if (typeof checked === "number") parts.push(`${checked} sources checked`);
  if (typeof added === "number") parts.push(`${added} articles added`);
  return parts.length > 0 ? parts.join(", ") : "Feeds refreshed";
}

export function errorMessage(error: unknown, fallback: string): string {
  return error instanceof Error && error.message ? error.message : fallback;
}
