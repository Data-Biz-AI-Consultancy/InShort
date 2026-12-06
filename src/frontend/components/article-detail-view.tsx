"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { PreferenceControls } from "@/components/preference-controls";
import { PreferenceMark } from "@/components/preference-mark";
import { deleteArticle, errorMessage, getArticle, preferArticle } from "@/lib/api";
import { articleTitle, formatPublished } from "@/lib/format";
import type { ArticleDetail, Preference } from "@/lib/types";

export function ArticleDetailView({ id }: { id: string }) {
  const router = useRouter();
  const [article, setArticle] = useState<ArticleDetail | null>(null);
  const [status, setStatus] = useState("Loading…");
  const [busy, setBusy] = useState(false);
  const [flash, setFlash] = useState(false);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const row = await getArticle(id);
        if (!cancelled) {
          setArticle(row);
          setStatus("");
        }
      } catch (error) {
        if (!cancelled) {
          setArticle(null);
          setStatus(errorMessage(error, "Article not found"));
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [id]);

  useEffect(() => {
    if (!flash) return;
    const timer = window.setTimeout(() => setFlash(false), 800);
    return () => window.clearTimeout(timer);
  }, [flash]);

  async function onPrefer(preference: Preference) {
    if (!article) return;
    setBusy(true);
    try {
      const updated = await preferArticle(article.id, preference);
      setArticle(updated);
      setFlash(true);
      setStatus(`Marked ${preference.replace("_", " ")}`);
    } catch (error) {
      setStatus(errorMessage(error, "Prefer failed"));
    } finally {
      setBusy(false);
    }
  }

  async function onDelete() {
    if (!article) return;
    if (!window.confirm("Delete this article?")) return;
    setBusy(true);
    try {
      await deleteArticle(article.id);
      router.push("/articles");
    } catch (error) {
      setStatus(errorMessage(error, "Delete failed"));
      setBusy(false);
    }
  }

  if (!article) {
    return (
      <main>
        <h1>Article</h1>
        <p className={`status${status ? " error" : ""}`}>{status}</p>
        <p>
          <a href="/articles">Back to articles</a>
        </p>
      </main>
    );
  }

  return (
    <main>
      <p className="meta" style={{ marginBottom: "1rem" }}>
        <a className="quiet" href="/articles">
          Articles
        </a>
        <span>·</span>
        <a className="quiet" href="/triage">
          Triage
        </a>
      </p>

      <div className="row" style={{ justifyContent: "space-between", marginBottom: "0.75rem" }}>
        <PreferenceMark preference={article.preference} />
        <span className="meta">{formatPublished(article.published_at)}</span>
      </div>

      <h1 className="article-title" style={{ fontSize: "2.5rem" }}>
        {articleTitle(article.title, article.canonical_url)}
      </h1>

      <p className="meta" style={{ marginBottom: "1.5rem" }}>
        {article.source_name || "Manual"}
        {article.author ? ` · ${article.author}` : ""}
        {article.priority === "high" ? " · high" : ""}
        {` · capture ${article.capture_status}`}
        {article.ai_score != null ? ` · Hermes score ${article.ai_score.toFixed(2)}` : ""}
        {` · source quality ${article.source_quality.toFixed(2)}`}
      </p>

      {article.canonical_url ? (
        <p style={{ marginBottom: "1.5rem" }}>
          <a href={article.canonical_url} target="_blank" rel="noreferrer">
            Open canonical URL
          </a>
        </p>
      ) : null}

      <div className="surface" style={{ marginBottom: "1.5rem" }}>
        <h2>Verdict</h2>
        <PreferenceControls value={article.preference} disabled={busy} onPrefer={onPrefer} />
        <p className={`status${flash ? " flash" : ""}`} style={{ marginTop: "0.75rem" }}>
          {status}
        </p>
      </div>

      <div className="surface" style={{ marginBottom: "1.5rem" }}>
        <h2>Extract</h2>
        {article.capture_note ? <p className="meta">{article.capture_note}</p> : null}
        <pre className="extract">{article.extracted_text || "No extracted text."}</pre>
      </div>

      <button type="button" className="btn-danger" disabled={busy} onClick={onDelete}>
        Delete article
      </button>
    </main>
  );
}
