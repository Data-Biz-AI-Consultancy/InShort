import {
  apiKeyCreated,
  apiKeyList,
  articleDetail,
  articleList,
  bulkPreferResult,
  errorMessage,
  exportPayload,
  sourceItem,
  sourceList,
  vaultOverview,
  vaultStats,
} from "@/lib/normalize";
import type {
  ApiKey,
  ApiKeyCreated,
  ArticleDetail,
  ArticleListItem,
  BulkPreferResult,
  ExportPayload,
  Preference,
  PreferenceFilter,
  Source,
  SourceCreate,
  SourcePatch,
  OllamaKeyTestResult,
  TriageSummaryResult,
  VaultOverview,
  VaultStats,
} from "@/lib/types";

/** Browser calls same-origin BFF; the route injects server-only API_TOKEN. */
export const API_BASE = "/bff";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

function detailMessage(data: unknown): string {
  if (!data || typeof data !== "object") return "Request failed";
  const detail = "detail" in data ? data.detail : data;
  if (typeof detail === "string" && detail.trim()) return detail;
  if (Array.isArray(detail)) {
    const messages = detail.map((item) => {
      if (typeof item === "string") return item;
      if (item && typeof item === "object" && "msg" in item) return String(item.msg);
      return "Request failed";
    });
    return messages.join("; ");
  }
  if (detail && typeof detail === "object" && "message" in detail && typeof detail.message === "string") {
    return detail.message;
  }
  return "Request failed";
}

async function request(path: string, init?: RequestInit): Promise<unknown> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: {
        Accept: "application/json",
        ...(init?.body ? { "Content-Type": "application/json" } : {}),
        ...init?.headers,
      },
    });
  } catch {
    throw new ApiError(0, "Cannot reach the InShort BFF");
  }

  if (response.status === 204) return null;

  const text = await response.text();
  let data: unknown = null;
  if (text) {
    try {
      data = JSON.parse(text) as unknown;
    } catch {
      if (!response.ok) throw new ApiError(response.status, text);
      throw new ApiError(response.status, "API returned non-JSON");
    }
  }
  if (!response.ok) throw new ApiError(response.status, detailMessage(data));
  return data;
}

function queryString(params: Record<string, string | number | undefined | null>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null || value === "") continue;
    search.set(key, String(value));
  }
  const qs = search.toString();
  return qs ? `?${qs}` : "";
}

export async function listSources(): Promise<Source[]> {
  return sourceList(await request("/api/sources"));
}

export async function createSource(payload: SourceCreate): Promise<Source> {
  const item = sourceItem(
    await request("/api/sources", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  );
  if (!item) throw new ApiError(500, "Source create returned an unexpected shape");
  return item;
}

export async function patchSource(id: number, payload: SourcePatch): Promise<Source> {
  const item = sourceItem(
    await request(`/api/sources/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  );
  if (!item) throw new ApiError(500, "Source patch returned an unexpected shape");
  return item;
}

export async function deleteSource(id: number): Promise<void> {
  await request(`/api/sources/${id}`, { method: "DELETE" });
}

export async function refreshFeeds(): Promise<Source[]> {
  return sourceList(await request("/api/ingest/refresh", { method: "POST" }));
}

export async function refreshSource(id: number): Promise<void> {
  await request(`/api/ingest/refresh/${id}`, { method: "POST" });
}

export async function listArticles(filters?: {
  preference?: PreferenceFilter;
  source_id?: number;
  q?: string;
}): Promise<ArticleListItem[]> {
  return articleList(
    await request(
      `/api/articles${queryString({
        preference: filters?.preference,
        source_id: filters?.source_id,
        q: filters?.q,
      })}`,
    ),
  );
}

export async function postTriageSummary(body?: {
  limit?: number;
  source_id?: number;
  q?: string;
  ollama_api_key?: string;
}): Promise<TriageSummaryResult> {
  const payload: Record<string, unknown> = {};
  if (body?.limit != null) payload.limit = body.limit;
  if (body?.source_id != null) payload.source_id = body.source_id;
  if (body?.q != null) payload.q = body.q;
  const key = body?.ollama_api_key?.trim();
  if (key) payload.ollama_api_key = key;
  const data = await request("/api/articles/triage/summary", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (!data || typeof data !== "object" || !("summary" in data)) {
    throw new ApiError(500, "Triage summary returned an unexpected shape");
  }
  const row = data as Record<string, unknown>;
  return {
    summary: String(row.summary ?? ""),
    article_ids: Array.isArray(row.article_ids)
      ? row.article_ids.map((id) => Number(id))
      : [],
    model: String(row.model ?? ""),
    article_count: Number(row.article_count ?? 0),
  };
}

export async function testOllamaApiKey(ollama_api_key?: string): Promise<OllamaKeyTestResult> {
  const payload: Record<string, unknown> = {};
  const key = ollama_api_key?.trim();
  if (key) payload.ollama_api_key = key;
  const data = await request("/api/ollama/test", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (!data || typeof data !== "object" || !("ok" in data) || !("message" in data)) {
    throw new ApiError(500, "Ollama key test returned an unexpected shape");
  }
  const row = data as Record<string, unknown>;
  return {
    ok: Boolean(row.ok),
    message: String(row.message ?? ""),
  };
}

export async function getTriage(filters?: {
  source_id?: number;
  q?: string;
  limit?: number;
  offset?: number;
}): Promise<ArticleDetail[]> {
  const data = await request(
    `/api/articles/triage${queryString({
      source_id: filters?.source_id,
      q: filters?.q,
      limit: filters?.limit,
      offset: filters?.offset,
    })}`,
  );
  const rows = Array.isArray(data) ? data : [];
  return rows.map((row) => articleDetail(row));
}

export async function getArticle(id: number | string): Promise<ArticleDetail> {
  return articleDetail(await request(`/api/articles/${id}`));
}

export async function preferArticle(
  id: number | string,
  preference: Preference,
): Promise<ArticleDetail> {
  return articleDetail(
    await request(`/api/articles/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ preference }),
    }),
  );
}

export async function preferBulk(
  ids: number[],
  preference: Preference,
): Promise<BulkPreferResult> {
  return bulkPreferResult(
    await request("/api/articles/bulk", {
      method: "PATCH",
      body: JSON.stringify({ ids, preference }),
    }),
  );
}

export async function deleteArticle(id: number | string): Promise<void> {
  await request(`/api/articles/${id}`, { method: "DELETE" });
}

export async function getOverview(): Promise<VaultOverview> {
  return vaultOverview(await request("/api/overview"));
}

export async function getStats(): Promise<VaultStats> {
  return vaultStats(await request("/api/stats"));
}

export async function exportJson(filters?: {
  min_preference?: Preference;
  source_id?: number;
  limit?: number;
}): Promise<ExportPayload> {
  return exportPayload(
    await request(
      `/api/export${queryString({
        min_preference: filters?.min_preference,
        source_id: filters?.source_id,
        limit: filters?.limit,
      })}`,
    ),
  );
}

export async function listApiKeys(): Promise<ApiKey[]> {
  return apiKeyList(await request("/api/api-keys"));
}

export async function createApiKey(name?: string): Promise<ApiKeyCreated> {
  const body =
    name != null && name.trim() ? JSON.stringify({ name: name.trim() }) : JSON.stringify({});
  const created = apiKeyCreated(
    await request("/api/api-keys", {
      method: "POST",
      body,
    }),
  );
  if (!created) throw new ApiError(500, "API key create returned an unexpected shape");
  return created;
}

export async function revokeApiKey(id: number | string): Promise<void> {
  await request(`/api/api-keys/${id}/revoke`, { method: "POST" });
}

export async function deleteApiKey(id: number | string): Promise<void> {
  await request(`/api/api-keys/${id}`, { method: "DELETE" });
}

export async function rotateApiKey(id: number | string): Promise<ApiKeyCreated> {
  const rotated = apiKeyCreated(
    await request(`/api/api-keys/${id}/rotate`, { method: "POST" }),
  );
  if (!rotated) throw new ApiError(500, "API key rotate returned an unexpected shape");
  return rotated;
}

export { errorMessage };
