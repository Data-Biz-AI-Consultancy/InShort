import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const fetchMock = vi.fn();

beforeEach(() => {
  fetchMock.mockReset();
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.resetModules();
});

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("lib/api request helpers", () => {
  it("lists sources through /bff and normalizes the payload", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse([{ id: 1, name: "Feed", feed_url: "https://example.com/feed" }]),
    );
    const { listSources, API_BASE } = await import("@/lib/api");
    const sources = await listSources();
    expect(API_BASE).toBe("/bff");
    expect(fetchMock).toHaveBeenCalledWith(
      "/bff/api/sources",
      expect.objectContaining({
        headers: expect.objectContaining({ Accept: "application/json" }),
      }),
    );
    expect(sources[0]?.name).toBe("Feed");
  });

  it("returns null on 204 deletes", async () => {
    fetchMock.mockResolvedValueOnce(new Response(null, { status: 204 }));
    const { deleteArticle } = await import("@/lib/api");
    await expect(deleteArticle(9)).resolves.toBeUndefined();
  });

  it("builds query strings and maps FastAPI detail errors", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse({ detail: "Article not found." }, 404));
    const { listArticles, ApiError } = await import("@/lib/api");
    await expect(listArticles({ preference: "signal", source_id: 2, q: "docs" })).rejects.toEqual(
      expect.objectContaining({ status: 404, message: "Article not found." }),
    );
    expect(fetchMock.mock.calls[0]?.[0]).toBe(
      "/bff/api/articles?preference=signal&source_id=2&q=docs",
    );
    expect(ApiError).toBeTypeOf("function");
  });

  it("posts triage executive summary through /bff", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse({
        summary: "Themes: data.",
        article_ids: [1, 2],
        model: "gemma4:31b",
        article_count: 2,
      }),
    );
    const { postTriageSummary } = await import("@/lib/api");
    await expect(postTriageSummary({ limit: 20 })).resolves.toMatchObject({
      summary: "Themes: data.",
      article_ids: [1, 2],
      model: "gemma4:31b",
      article_count: 2,
    });
    expect(fetchMock).toHaveBeenCalledWith(
      "/bff/api/articles/triage/summary",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ limit: 20 }),
      }),
    );
  });

  it("sends ollama_api_key only when non-empty", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse({
        summary: "ok",
        article_ids: [],
        model: "gemma4:31b",
        article_count: 0,
      }),
    );
    const { postTriageSummary } = await import("@/lib/api");
    await postTriageSummary({ limit: 5, ollama_api_key: "  sk-ui  " });
    expect(fetchMock).toHaveBeenCalledWith(
      "/bff/api/articles/triage/summary",
      expect.objectContaining({
        body: JSON.stringify({ limit: 5, ollama_api_key: "sk-ui" }),
      }),
    );
  });

  it("posts Ollama key test through /bff", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse({ ok: true, message: "Ollama Cloud API key works (2 models visible)." }),
    );
    const { testOllamaApiKey } = await import("@/lib/api");
    await expect(testOllamaApiKey("  sk-test  ")).resolves.toEqual({
      ok: true,
      message: "Ollama Cloud API key works (2 models visible).",
    });
    expect(fetchMock).toHaveBeenCalledWith(
      "/bff/api/ollama/test",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ ollama_api_key: "sk-test" }),
      }),
    );
  });

  it("omits empty ollama_api_key on key test", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse({ ok: true, message: "Ollama Cloud API key works." }));
    const { testOllamaApiKey } = await import("@/lib/api");
    await testOllamaApiKey("   ");
    expect(fetchMock).toHaveBeenCalledWith(
      "/bff/api/ollama/test",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({}),
      }),
    );
  });

  it("prefers bulk, overview, and stats endpoints", async () => {
    fetchMock
      .mockResolvedValueOnce(jsonResponse({ updated: 2 }))
      .mockResolvedValueOnce(
        jsonResponse({
          sources_total: 3,
          sources_enabled: 2,
          to_review: 4,
          total_articles: 5,
          source_kinds: [{ id: "substack", label: "Substack", source_count: 2 }],
        }),
      )
      .mockResolvedValueOnce(jsonResponse({ total_articles: 5, signal_pct: 20, noise_pct: 10, sources: [] }));
    const { preferBulk, getOverview, getStats } = await import("@/lib/api");
    await expect(preferBulk([1, 2], "gold")).resolves.toEqual({ updated: 2 });
    await expect(getOverview()).resolves.toMatchObject({ to_review: 4, sources_enabled: 2 });
    await expect(getStats()).resolves.toMatchObject({ total_articles: 5 });
  });

  it("surfaces network failures as ApiError status 0", async () => {
    fetchMock.mockRejectedValueOnce(new TypeError("offline"));
    const { refreshFeeds, ApiError } = await import("@/lib/api");
    try {
      await refreshFeeds();
      expect.unreachable("expected ApiError");
    } catch (error) {
      expect(error).toBeInstanceOf(ApiError);
      expect(error).toMatchObject({
        status: 0,
        message: "Cannot reach the InShort BFF",
      });
    }
  });

  it("lists, creates, and revokes agent API keys through /bff", async () => {
    fetchMock
      .mockResolvedValueOnce(
        jsonResponse([
          {
            id: 1,
            name: "hermes",
            prefix: "abc12345",
            created_at: "2026-03-01T12:00:00Z",
            revoked_at: null,
          },
        ]),
      )
      .mockResolvedValueOnce(
        jsonResponse({
          id: 2,
          name: "agent",
          prefix: "xyz98765",
          created_at: "2026-03-02T12:00:00Z",
          revoked_at: null,
          token: "xyz98765-full-token-once",
        }),
      )
      .mockResolvedValueOnce(
        jsonResponse({
          id: 2,
          name: "agent",
          prefix: "rot98765",
          created_at: "2026-03-02T12:00:00Z",
          revoked_at: null,
          token: "rot98765-rotated-once",
        }),
      )
      .mockResolvedValueOnce(new Response(null, { status: 204 }))
      .mockResolvedValueOnce(new Response(null, { status: 204 }));
    const { listApiKeys, createApiKey, rotateApiKey, revokeApiKey, deleteApiKey } =
      await import("@/lib/api");
    await expect(listApiKeys()).resolves.toEqual([
      {
        id: 1,
        name: "hermes",
        prefix: "abc12345",
        created_at: "2026-03-01T12:00:00Z",
        revoked_at: null,
      },
    ]);
    expect(fetchMock.mock.calls[0]?.[0]).toBe("/bff/api/api-keys");
    await expect(createApiKey("agent")).resolves.toMatchObject({
      id: 2,
      token: "xyz98765-full-token-once",
      prefix: "xyz98765",
    });
    expect(fetchMock.mock.calls[1]?.[0]).toBe("/bff/api/api-keys");
    expect(fetchMock.mock.calls[1]?.[1]).toMatchObject({
      method: "POST",
      body: JSON.stringify({ name: "agent" }),
    });
    await expect(rotateApiKey(2)).resolves.toMatchObject({
      id: 2,
      token: "rot98765-rotated-once",
      prefix: "rot98765",
    });
    expect(fetchMock.mock.calls[2]?.[0]).toBe("/bff/api/api-keys/2/rotate");
    expect(fetchMock.mock.calls[2]?.[1]).toMatchObject({ method: "POST" });
    await expect(revokeApiKey(2)).resolves.toBeUndefined();
    expect(fetchMock.mock.calls[3]?.[0]).toBe("/bff/api/api-keys/2/revoke");
    expect(fetchMock.mock.calls[3]?.[1]).toMatchObject({ method: "POST" });
    await expect(deleteApiKey(2)).resolves.toBeUndefined();
    expect(fetchMock.mock.calls[4]?.[0]).toBe("/bff/api/api-keys/2");
    expect(fetchMock.mock.calls[4]?.[1]).toMatchObject({ method: "DELETE" });
  });

  it("omits empty name on API key create", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse({
        id: 3,
        name: "agent",
        prefix: "tok12345",
        created_at: "2026-03-03T12:00:00Z",
        revoked_at: null,
        token: "tok12345-secret",
      }),
    );
    const { createApiKey } = await import("@/lib/api");
    await createApiKey("   ");
    expect(fetchMock).toHaveBeenCalledWith(
      "/bff/api/api-keys",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({}),
      }),
    );
  });
});
