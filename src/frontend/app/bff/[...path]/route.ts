import { NextRequest, NextResponse } from "next/server";

const API_INTERNAL_URL = (process.env.API_INTERNAL_URL || "http://localhost:8010").replace(
  /\/$/,
  "",
);
const API_TOKEN = process.env.API_TOKEN || "";

type RouteContext = {
  params: Promise<{ path: string[] }>;
};

async function proxy(request: NextRequest, context: RouteContext): Promise<NextResponse> {
  const { path } = await context.params;
  if (!path?.length) {
    return NextResponse.json({ detail: "Missing upstream path." }, { status: 400 });
  }

  const upstream = new URL(`${API_INTERNAL_URL}/${path.join("/")}`);
  upstream.search = request.nextUrl.search;

  const headers = new Headers();
  headers.set("Accept", request.headers.get("Accept") || "application/json");
  const contentType = request.headers.get("Content-Type");
  if (contentType) headers.set("Content-Type", contentType);
  if (API_TOKEN) headers.set("Authorization", `Bearer ${API_TOKEN}`);

  const init: RequestInit = {
    method: request.method,
    headers,
    cache: "no-store",
  };

  if (request.method !== "GET" && request.method !== "HEAD") {
    const body = await request.arrayBuffer();
    if (body.byteLength > 0) init.body = body;
  }

  let response: Response;
  try {
    response = await fetch(upstream, init);
  } catch {
    return NextResponse.json(
      { detail: `Cannot reach API at ${API_INTERNAL_URL}` },
      { status: 502 },
    );
  }

  if (response.status === 204) {
    return new NextResponse(null, { status: 204 });
  }

  const payload = await response.arrayBuffer();
  const out = new NextResponse(payload, { status: response.status });
  const responseType = response.headers.get("Content-Type");
  if (responseType) out.headers.set("Content-Type", responseType);
  return out;
}

export const GET = proxy;
export const POST = proxy;
export const PUT = proxy;
export const PATCH = proxy;
export const DELETE = proxy;
