import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";

const fetchMock = vi.fn();

async function loadProxy() {
  vi.resetModules();
  return import("@/app/bff/[...path]/route");
}

function context(path: string[]) {
  return { params: Promise.resolve({ path }) };
}

beforeEach(() => {
  fetchMock.mockReset();
  vi.stubGlobal("fetch", fetchMock);
  process.env.API_INTERNAL_URL = "http://api:8010";
  process.env.API_TOKEN = "test-token";
});

afterEach(() => {
  vi.unstubAllGlobals();
  delete process.env.API_INTERNAL_URL;
  delete process.env.API_TOKEN;
  vi.resetModules();
});

describe("BFF /bff/[...path] proxy", () => {
  it("injects Authorization Bearer from server-only API_TOKEN", async () => {
    fetchMock.mockResolvedValueOnce(
      new Response(JSON.stringify({ ok: true }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    const { GET } = await loadProxy();
    const request = new NextRequest("http://localhost:3000/bff/api/sources?q=hi");
    const response = await GET(request, context(["api", "sources"]));

    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [upstream, init] = fetchMock.mock.calls[0] as [URL, RequestInit];
    expect(String(upstream)).toBe("http://api:8010/api/sources?q=hi");
    expect(new Headers(init.headers).get("Authorization")).toBe("Bearer test-token");
    expect(response.status).toBe(200);
    await expect(response.json()).resolves.toEqual({ ok: true });
  });

  it("returns empty 204 when upstream is 204", async () => {
    fetchMock.mockResolvedValueOnce(new Response(null, { status: 204 }));
    const { DELETE } = await loadProxy();
    const request = new NextRequest("http://localhost:3000/bff/api/articles/9", {
      method: "DELETE",
    });
    const response = await DELETE(request, context(["api", "articles", "9"]));
    expect(response.status).toBe(204);
    expect(await response.text()).toBe("");
  });

  it("omits Authorization when API_TOKEN is unset", async () => {
    delete process.env.API_TOKEN;
    fetchMock.mockResolvedValueOnce(new Response("{}", { status: 200 }));
    const { GET } = await loadProxy();
    await GET(new NextRequest("http://localhost:3000/bff/api/stats"), context(["api", "stats"]));
    const init = fetchMock.mock.calls[0]?.[1] as RequestInit;
    expect(new Headers(init.headers).get("Authorization")).toBeNull();
  });

  it("returns 400 for missing path and 502 when upstream is unreachable", async () => {
    const { GET } = await loadProxy();
    const missing = await GET(
      new NextRequest("http://localhost:3000/bff/"),
      context([]),
    );
    expect(missing.status).toBe(400);

    fetchMock.mockRejectedValueOnce(new TypeError("ECONNREFUSED"));
    const failed = await GET(
      new NextRequest("http://localhost:3000/bff/api/health"),
      context(["api", "health"]),
    );
    expect(failed.status).toBe(502);
    await expect(failed.json()).resolves.toMatchObject({
      detail: expect.stringContaining("http://api:8010"),
    });
  });

  it("forwards non-GET bodies", async () => {
    fetchMock.mockResolvedValueOnce(new Response("{}", { status: 201 }));
    const { POST } = await loadProxy();
    const body = JSON.stringify({ name: "Feed", feed_url: "https://example.com/feed" });
    const request = new NextRequest("http://localhost:3000/bff/api/sources", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body,
    });
    await POST(request, context(["api", "sources"]));
    const init = fetchMock.mock.calls[0]?.[1] as RequestInit;
    expect(init.method).toBe("POST");
    expect(new Headers(init.headers).get("Content-Type")).toBe("application/json");
    expect(init.body).toBeInstanceOf(ArrayBuffer);
    expect(new TextDecoder().decode(init.body as ArrayBuffer)).toBe(body);
  });
});
