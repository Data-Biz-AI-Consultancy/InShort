"use client";

import { useCallback, useEffect, useState } from "react";

import { PreferenceControls } from "@/components/preference-controls";
import {
  errorMessage,
  getTriage,
  listSources,
  postTriageSummary,
  preferArticle,
  preferBulk,
  refreshFeeds,
} from "@/lib/api";
import { articleTitle, formatPublished } from "@/lib/format";
import {
  clearOllamaApiKey,
  hasStoredOllamaKey,
  loadOllamaApiKey,
  saveOllamaApiKey,
} from "@/lib/ollama-key-vault";
import { sourcesBusy } from "@/lib/normalize";
import type { ArticleDetail, Preference, Source, TriageSummaryResult } from "@/lib/types";

const POLL_MS = 2000;

export function TriageView() {
  const [articles, setArticles] = useState<ArticleDetail[]>([]);
  const [selected, setSelected] = useState<Set<number>>(new Set());
  const [status, setStatus] = useState("");
  const [flash, setFlash] = useState(false);
  const [busy, setBusy] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [summary, setSummary] = useState<TriageSummaryResult | null>(null);
  const [summaryBusy, setSummaryBusy] = useState(false);
  const [ollamaKeyDraft, setOllamaKeyDraft] = useState("");
  const [ollamaKeySaved, setOllamaKeySaved] = useState(false);
  const [ollamaKeyBusy, setOllamaKeyBusy] = useState(false);

  const load = useCallback(async () => {
    const rows = await getTriage({ limit: 20, offset: 0 });
    setArticles(rows);
    setSelected(new Set());
  }, []);

  useEffect(() => {
    setOllamaKeySaved(hasStoredOllamaKey());
  }, []);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        await load();
        if (!cancelled) setStatus("");
      } catch (error) {
        if (!cancelled) setStatus(errorMessage(error, "Failed to load triage"));
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [load]);

  useEffect(() => {
    if (!refreshing) return;
    let cancelled = false;
    const tick = async () => {
      try {
        const sources: Source[] = await listSources();
        if (cancelled) return;
        if (!sourcesBusy(sources)) {
          setRefreshing(false);
          await load();
          setFlash(true);
          setStatus("Refresh complete");
          return;
        }
        setStatus("Refreshing feeds…");
      } catch (error) {
        if (!cancelled) {
          setRefreshing(false);
          setStatus(errorMessage(error, "Refresh poll failed"));
        }
      }
    };
    void tick();
    const id = window.setInterval(() => void tick(), POLL_MS);
    return () => {
      cancelled = true;
      window.clearInterval(id);
    };
  }, [refreshing, load]);

  useEffect(() => {
    if (!flash) return;
    const id = window.setTimeout(() => setFlash(false), 800);
    return () => window.clearTimeout(id);
  }, [flash]);

  async function onSaveOllamaKey() {
    setOllamaKeyBusy(true);
    const trimmed = ollamaKeyDraft.trim();
    try {
      await saveOllamaApiKey(ollamaKeyDraft);
      setOllamaKeySaved(hasStoredOllamaKey());
      setOllamaKeyDraft("");
      setStatus(trimmed ? "Ollama API key saved for this tab" : "Ollama API key cleared");
    } catch (error) {
      setStatus(errorMessage(error, "Could not save Ollama API key"));
    } finally {
      setOllamaKeyBusy(false);
    }
  }

  async function onClearOllamaKey() {
    clearOllamaApiKey();
    setOllamaKeyDraft("");
    setOllamaKeySaved(false);
    setStatus("Ollama API key cleared");
  }

  async function resolveOllamaKeyForSummary(): Promise<string | undefined> {
    const draft = ollamaKeyDraft.trim();
    if (draft) return draft;
    const stored = await loadOllamaApiKey();
    return stored?.trim() || undefined;
  }

  async function onExecutiveSummary() {
    setSummaryBusy(true);
    setSummary(null);
    setStatus("Drafting executive summary…");
    try {
      const ollama_api_key = await resolveOllamaKeyForSummary();
      const result = await postTriageSummary({ limit: 20, ollama_api_key });
      setSummary(result);
      setFlash(true);
      setStatus(
        result.article_count > 0
          ? `Brief ready · ${result.article_count} articles · ${result.model}`
          : result.summary,
      );
    } catch (error) {
      setStatus(errorMessage(error, "Executive summary failed"));
    } finally {
      setSummaryBusy(false);
    }
  }

  async function onRefresh() {
    setBusy(true);
    setStatus("Starting refresh…");
    try {
      await refreshFeeds();
      setRefreshing(true);
    } catch (error) {
      setStatus(errorMessage(error, "Refresh failed"));
    } finally {
      setBusy(false);
    }
  }

  async function onPrefer(id: number, preference: Preference) {
    setBusy(true);
    try {
      await preferArticle(id, preference);
      setArticles((prev) => prev.filter((article) => article.id !== id));
      setSelected((prev) => {
        const next = new Set(prev);
        next.delete(id);
        return next;
      });
      setFlash(true);
      setStatus(`Marked ${preference.replace("_", " ")}`);
    } catch (error) {
      setStatus(errorMessage(error, "Prefer failed"));
    } finally {
      setBusy(false);
    }
  }

  async function onBulk(preference: Preference) {
    const ids = [...selected];
    if (ids.length === 0) return;
    setBusy(true);
    try {
      const result = await preferBulk(ids, preference);
      setArticles((prev) => prev.filter((article) => !selected.has(article.id)));
      setSelected(new Set());
      setFlash(true);
      setStatus(`Updated ${result.updated}`);
    } catch (error) {
      setStatus(errorMessage(error, "Bulk prefer failed"));
    } finally {
      setBusy(false);
    }
  }

  function toggle(id: number) {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  return (
    <main>
      <div className="row" style={{ justifyContent: "space-between", marginBottom: "1.5rem" }}>
        <div>
          <h1>Triage</h1>
          <p className="lede">Rate unrated captures. Gold is scarce.</p>
        </div>
        <div className="row" style={{ gap: "0.75rem", flexWrap: "wrap", justifyContent: "flex-end" }}>
          <input
            type="password"
            className="ollama-key-input"
            placeholder={ollamaKeySaved && !ollamaKeyDraft ? "••••••••" : "Ollama API key"}
            value={ollamaKeyDraft}
            autoComplete="off"
            spellCheck={false}
            disabled={busy || refreshing || summaryBusy || ollamaKeyBusy}
            onChange={(event) => setOllamaKeyDraft(event.target.value)}
            aria-label="Ollama API key"
          />
          <button
            type="button"
            className="btn-ghost quiet"
            disabled={busy || refreshing || summaryBusy || ollamaKeyBusy || !ollamaKeyDraft.trim()}
            onClick={() => void onSaveOllamaKey()}
          >
            Save key
          </button>
          {ollamaKeySaved ? (
            <button
              type="button"
              className="btn-ghost quiet"
              disabled={busy || refreshing || summaryBusy || ollamaKeyBusy}
              onClick={onClearOllamaKey}
            >
              Clear key
            </button>
          ) : null}
          <button
            type="button"
            className="btn-secondary"
            disabled={busy || refreshing || summaryBusy}
            onClick={onExecutiveSummary}
          >
            {summaryBusy ? "Summarizing…" : "Executive summary"}
          </button>
          <button type="button" className="btn-primary" disabled={busy || refreshing} onClick={onRefresh}>
            Refresh feeds
          </button>
        </div>
      </div>

      <p className={`status${flash ? " flash" : ""}${status.toLowerCase().includes("fail") ? " error" : ""}`}>
        {status}
      </p>

      {summary ? (
        <section className="surface" style={{ marginBottom: "1.5rem", padding: "1.25rem" }}>
          <div className="row" style={{ justifyContent: "space-between", marginBottom: "0.75rem" }}>
            <h2 style={{ fontSize: "1.125rem", margin: 0 }}>Executive brief</h2>
            <button
              type="button"
              className="btn-ghost quiet"
              disabled={summaryBusy}
              onClick={() => setSummary(null)}
            >
              Dismiss
            </button>
          </div>
          <p className="meta" style={{ marginBottom: "1rem" }}>
            {summary.article_count} article{summary.article_count === 1 ? "" : "s"} · {summary.model}
          </p>
          <div className="executive-summary">{summary.summary}</div>
        </section>
      ) : null}

      {selected.size > 0 ? (
        <div className="row" style={{ marginBottom: "1.25rem" }}>
          <span className="meta">{selected.size} selected</span>
          <PreferenceControls disabled={busy} onPrefer={onBulk} />
        </div>
      ) : null}

      {articles.length === 0 ? (
        <p className="empty">No unrated articles. Refresh feeds or check Sources.</p>
      ) : (
        <div className="stack">
          {articles.map((article) => (
            <article key={article.id} className="surface">
              <div className="row" style={{ justifyContent: "space-between", marginBottom: "0.75rem" }}>
                <label className="row" style={{ gap: "0.5rem" }}>
                  <input
                    type="checkbox"
                    checked={selected.has(article.id)}
                    onChange={() => toggle(article.id)}
                    style={{ width: "auto" }}
                  />
                  <span className="meta">
                    {article.source_name || "Manual"} · {formatPublished(article.published_at)}
                    {article.priority === "high" ? " · high" : ""}
                    {article.ai_score != null ? ` · ai ${article.ai_score.toFixed(2)}` : ""}
                  </span>
                </label>
                <a className="quiet" href={`/articles/${article.id}`}>
                  Open
                </a>
              </div>
              <h2 className="article-title">{articleTitle(article.title, article.canonical_url)}</h2>
              {article.canonical_url ? (
                <p className="meta">
                  <a href={article.canonical_url} target="_blank" rel="noreferrer">
                    Canonical
                  </a>
                </p>
              ) : null}
              <pre className="extract" style={{ marginTop: "1rem", maxHeight: "14rem", overflow: "auto" }}>
                {article.extracted_text || article.capture_note || "No extracted text."}
              </pre>
              <div style={{ marginTop: "1.25rem" }}>
                <PreferenceControls disabled={busy} onPrefer={(preference) => onPrefer(article.id, preference)} />
              </div>
            </article>
          ))}
        </div>
      )}
    </main>
  );
}
