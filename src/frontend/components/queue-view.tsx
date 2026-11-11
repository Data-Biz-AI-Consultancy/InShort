"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";

import { CaptureBadge } from "@/components/capture-badge";
import { TriageFlagButtons } from "@/components/triage-flags";
import { listArticles, refreshFeeds, submitUrl } from "@/lib/api";
import { articleTitle, formatPublished } from "@/lib/format";
import { errorMessage, sortQueue } from "@/lib/normalize";
import type { ArticleListItem, TriageFlags } from "@/lib/types";

export function QueueView() {
  const [articles, setArticles] = useState<ArticleListItem[]>([]);
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(true);
  const [pending, setPending] = useState(false);
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      setArticles(sortQueue(await listArticles()));
    } catch (err) {
      setError(errorMessage(err, "Could not load the queue"));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void load();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  async function refresh() {
    setPending(true);
    setStatus(null);
    setError(null);
    try {
      setStatus(await refreshFeeds());
      setArticles(sortQueue(await listArticles()));
    } catch (err) {
      setError(errorMessage(err, "Could not refresh feeds"));
    } finally {
      setPending(false);
    }
  }

  async function addUrl(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextUrl = url.trim();
    if (!nextUrl) return;
    setPending(true);
    setStatus(null);
    setError(null);
    try {
      await submitUrl(nextUrl);
      setUrl("");
      setStatus("URL submitted");
      setArticles(sortQueue(await listArticles()));
    } catch (err) {
      setError(errorMessage(err, "Could not add that URL"));
    } finally {
      setPending(false);
    }
  }

  function applyFlags(id: number, flags: Partial<TriageFlags>) {
    setArticles((current) =>
      current.map((article) => (article.id === id ? { ...article, ...flags } : article)),
    );
  }

  return (
    <main>
      <div className="page-heading">
        <h1>Reading queue</h1>
        <button type="button" onClick={() => void refresh()} disabled={pending}>
          Refresh feeds
        </button>
      </div>
      <form className="url-form" onSubmit={(event) => void addUrl(event)}>
        <label htmlFor="manual-url">Manual URL</label>
        <input
          id="manual-url"
          type="url"
          required
          value={url}
          placeholder="https://"
          onChange={(event) => setUrl(event.target.value)}
        />
        <button type="submit" disabled={pending}>
          Add URL
        </button>
      </form>
      <p aria-live="polite" className="status">
        {status}
      </p>
      {error ? (
        <p role="alert" className="error">
          {error}
        </p>
      ) : null}
      {loading ? <p>Loading articles…</p> : null}
      {!loading && articles.length === 0 ? (
        <p>No articles yet. Refresh feeds or add a URL.</p>
      ) : null}
      <div className="queue">
        {articles.map((article) => {
          const priority = article.source?.priority === "high" ? "high" : article.source ? "normal" : null;
          return (
            <article key={article.id} className={priority ? `card priority-${priority}` : "card"}>
              <h2>
                <Link href={`/articles/${article.id}`}>
                  {articleTitle(article.title, article.canonical_url)}
                </Link>
              </h2>
              <p className="meta">
                <span>{article.source?.name ?? "Manual URL"}</span>
                {priority ? (
                  <span>{priority === "high" ? "High priority" : "Normal priority"}</span>
                ) : null}
                <span>{formatPublished(article.published_at)}</span>
              </p>
              <CaptureBadge status={article.capture_status} note={article.capture_note} />
              {article.summary ? (
                <p className="tldr">
                  <span className="summary-label">Summary</span>
                  {article.capture_status === "full"
                    ? article.summary.body
                    : `Incomplete extract. ${article.summary.body}`}
                </p>
              ) : null}
              <TriageFlagButtons
                articleId={article.id}
                flags={article}
                onChange={(flags) => applyFlags(article.id, flags)}
              />
            </article>
          );
        })}
      </div>
    </main>
  );
}
