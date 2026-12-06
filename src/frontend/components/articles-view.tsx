"use client";

import { useCallback, useEffect, useState } from "react";

import { PreferenceMark } from "@/components/preference-mark";
import { errorMessage, listArticles, listSources } from "@/lib/api";
import { articleTitle, formatPublished } from "@/lib/format";
import type { ArticleListItem, PreferenceFilter, Source } from "@/lib/types";

export function ArticlesView() {
  const [articles, setArticles] = useState<ArticleListItem[]>([]);
  const [sources, setSources] = useState<Source[]>([]);
  const [preference, setPreference] = useState<PreferenceFilter | "">("");
  const [sourceId, setSourceId] = useState("");
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");

  const load = useCallback(async () => {
    const [rows, sourceRows] = await Promise.all([
      listArticles({
        preference: preference || undefined,
        source_id: sourceId ? Number(sourceId) : undefined,
        q: q.trim() || undefined,
      }),
      listSources(),
    ]);
    setArticles(rows);
    setSources(sourceRows);
  }, [preference, sourceId, q]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        await load();
        if (!cancelled) setStatus("");
      } catch (error) {
        if (!cancelled) setStatus(errorMessage(error, "Failed to load articles"));
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [load]);

  return (
    <main>
      <h1>Articles</h1>
      <p className="lede">Filter the vault by preference, source, or text.</p>

      <div className="filters">
        <div className="field">
          <label htmlFor="preference">Preference</label>
          <select
            id="preference"
            value={preference}
            onChange={(event) => setPreference(event.target.value as PreferenceFilter | "")}
          >
            <option value="">All</option>
            <option value="gold">Gold</option>
            <option value="useful">Useful</option>
            <option value="not_useful">Not useful</option>
            <option value="none">Unrated</option>
          </select>
        </div>
        <div className="field">
          <label htmlFor="source">Source</label>
          <select id="source" value={sourceId} onChange={(event) => setSourceId(event.target.value)}>
            <option value="">All sources</option>
            {sources.map((source) => (
              <option key={source.id} value={source.id}>
                {source.name}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="q">Search</label>
          <input
            id="q"
            value={q}
            onChange={(event) => setQ(event.target.value)}
            placeholder="Title or body"
          />
        </div>
      </div>

      <p className={`status${status ? " error" : ""}`}>{status}</p>

      {articles.length === 0 ? (
        <p className="empty">No articles match.</p>
      ) : (
        <div className="stack">
          {articles.map((article) => (
            <a
              key={article.id}
              href={`/articles/${article.id}`}
              className={`surface${article.preference === "not_useful" ? " demoted" : ""}`}
              style={{ display: "block", borderBottom: "none" }}
            >
              <div className="row" style={{ justifyContent: "space-between" }}>
                <PreferenceMark preference={article.preference} />
                <span className="meta">{formatPublished(article.published_at)}</span>
              </div>
              <h2 className="article-title" style={{ marginTop: "0.75rem" }}>
                {articleTitle(article.title)}
              </h2>
              <p className="meta">
                {article.source_name || "Manual"}
                {article.priority === "high" ? " · high" : ""}
                {article.capture_status !== "full" ? ` · ${article.capture_status}` : ""}
              </p>
            </a>
          ))}
        </div>
      )}
    </main>
  );
}
