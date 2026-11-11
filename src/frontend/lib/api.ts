import {
  articleDetail,
  articleList,
  chatMessages,
  notionResult,
  refreshSummary,
  settingsValues,
  textFromResponse,
  triagePatch,
} from "@/lib/normalize";
import type {
  ArticleDetail,
  ArticleListItem,
  ChatMessage,
  NotionResult,
  SettingsValues,
  TextRecord,
  TriageFlags,
} from "@/lib/types";

export const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8010";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

function detailMessage(data: unknown): string {
  if (!data || typeof data !== "object") return "Request failed";
  if ("error_message" in data && typeof data.error_message === "string" && data.error_message.trim()) {
    return data.error_message;
  }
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
    throw new ApiError(0, `Cannot reach the API at ${API_BASE}`);
  }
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

export async function refreshFeeds(): Promise<string> {
  return refreshSummary(await request("/api/ingest/refresh", { method: "POST" }));
}

export async function submitUrl(url: string): Promise<void> {
  await request("/api/ingest/url", {
    method: "POST",
    body: JSON.stringify({ url }),
  });
}

export async function listArticles(): Promise<ArticleListItem[]> {
  return articleList(await request("/api/articles"));
}

export async function getArticle(id: string): Promise<ArticleDetail> {
  return articleDetail(await request(`/api/articles/${id}`));
}

export async function patchArticle(
  id: number | string,
  patch: Partial<TriageFlags>,
): Promise<Partial<TriageFlags>> {
  const data = await request(`/api/articles/${id}`, {
    method: "PATCH",
    body: JSON.stringify(patch),
  });
  return triagePatch(data, patch);
}

export async function summarizeArticle(id: string): Promise<TextRecord> {
  const data = await request(`/api/articles/${id}/summarize`, { method: "POST" });
  return textFromResponse(data, "summary");
}

export async function saveNotes(id: string, body: string): Promise<void> {
  await request(`/api/articles/${id}/notes`, {
    method: "PUT",
    body: JSON.stringify({ body }),
  });
}

export async function listMessages(id: string): Promise<ChatMessage[]> {
  return chatMessages(await request(`/api/articles/${id}/messages`));
}

export async function sendMessage(id: string, content: string): Promise<string | null> {
  const data = await request(`/api/articles/${id}/messages`, {
    method: "POST",
    body: JSON.stringify({ content }),
  });
  if (data && typeof data === "object" && "error" in data && typeof data.error === "string") {
    const message = data.error.trim();
    return message || null;
  }
  return null;
}

export async function createDraft(id: string): Promise<TextRecord> {
  const data = await request(`/api/articles/${id}/draft`, { method: "POST" });
  return textFromResponse(data, "draft");
}

export async function saveDraft(id: string, body: string): Promise<void> {
  await request(`/api/articles/${id}/draft`, {
    method: "PUT",
    body: JSON.stringify({ body }),
  });
}

export async function saveToNotion(id: string): Promise<NotionResult> {
  try {
    return notionResult(await request(`/api/articles/${id}/notion`, { method: "POST" }));
  } catch (error) {
    if (error instanceof ApiError) {
      return { status: "failed", notion_url: null, error_message: error.message };
    }
    throw error;
  }
}

export async function getSettings(): Promise<SettingsValues> {
  return settingsValues(await request("/api/settings"));
}

export async function saveSettings(values: SettingsValues): Promise<SettingsValues> {
  return settingsValues(
    await request("/api/settings", {
      method: "PUT",
      body: JSON.stringify(values),
    }),
    values,
  );
}

export async function exportJson(): Promise<unknown> {
  return request("/api/export");
}
