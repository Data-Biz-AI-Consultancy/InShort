"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";

import { CaptureBadge, captureWarning } from "@/components/capture-badge";
import { TriageFlagButtons } from "@/components/triage-flags";
import {
  createDraft,
  getArticle,
  listMessages,
  saveDraft,
  saveNotes,
  saveToNotion,
  sendMessage,
  summarizeArticle,
} from "@/lib/api";
import { articleTitle, formatPublished } from "@/lib/format";
import { errorMessage } from "@/lib/normalize";
import type { ArticleDetail, ChatMessage, TriageFlags } from "@/lib/types";

export function ArticleWorkspace({ articleId }: { articleId: string }) {
  const [article, setArticle] = useState<ArticleDetail | null>(null);
  const [notes, setNotes] = useState("");
  const [draft, setDraft] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [chat, setChat] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [summaryError, setSummaryError] = useState<string | null>(null);
  const [notesStatus, setNotesStatus] = useState<string | null>(null);
  const [chatError, setChatError] = useState<string | null>(null);
  const [draftStatus, setDraftStatus] = useState<string | null>(null);
  const [notionUrl, setNotionUrl] = useState<string | null>(null);
  const [notionError, setNotionError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    getArticle(articleId)
      .then((next) => {
        if (cancelled) return;
        setArticle(next);
        setNotes(next.note?.body ?? "");
        setDraft(next.draft?.body ?? "");
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(errorMessage(err, "Could not load this article"));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    listMessages(articleId)
      .then((next) => {
        if (!cancelled) setMessages(next);
      })
      .catch((err: unknown) => {
        if (!cancelled) setChatError(errorMessage(err, "Could not load messages"));
      });
    return () => {
      cancelled = true;
    };
  }, [articleId]);

  function applyFlags(flags: Partial<TriageFlags>) {
    setArticle((current) => (current ? { ...current, ...flags } : current));
  }

  async function writeSummary() {
    setBusy("summary");
    setSummaryError(null);
    try {
      const summary = await summarizeArticle(articleId);
      setArticle((current) => (current ? { ...current, summary } : current));
    } catch (err) {
      setSummaryError(errorMessage(err, "Could not write a summary"));
    } finally {
      setBusy(null);
    }
  }

  async function persistNotes(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy("notes");
    setNotesStatus(null);
    try {
      await saveNotes(articleId, notes);
      setNotesStatus("Notes saved");
    } catch (err) {
      setNotesStatus(errorMessage(err, "Could not save notes"));
    } finally {
      setBusy(null);
    }
  }

  async function submitChat(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const content = chat.trim();
    if (!content) return;
    setBusy("chat");
    setChatError(null);
    try {
      const replyError = await sendMessage(articleId, content);
      setChat("");
      setMessages(await listMessages(articleId));
      if (replyError) setChatError(replyError);
    } catch (err) {
      setChatError(errorMessage(err, "Could not send that message"));
    } finally {
      setBusy(null);
    }
  }

  async function generateDraft() {
    setBusy("draft");
    setDraftStatus(null);
    try {
      const next = await createDraft(articleId);
      setDraft(next.body);
      setDraftStatus("Draft ready to edit and copy");
    } catch (err) {
      setDraftStatus(errorMessage(err, "Could not generate a draft"));
    } finally {
      setBusy(null);
    }
  }

  async function persistDraft() {
    setBusy("draft-save");
    setDraftStatus(null);
    try {
      await saveDraft(articleId, draft);
      setDraftStatus("Draft saved");
    } catch (err) {
      setDraftStatus(errorMessage(err, "Could not save the draft"));
    } finally {
      setBusy(null);
    }
  }

  async function copyDraft() {
    setDraftStatus(null);
    try {
      await navigator.clipboard.writeText(draft);
      setDraftStatus("Copied");
    } catch {
      setDraftStatus("Could not copy the draft");
    }
  }

  async function notionSave() {
    setBusy("notion");
    setNotionUrl(null);
    setNotionError(null);
    try {
      const result = await saveToNotion(articleId);
      if (result.status === "success" && result.notion_url) {
        setNotionUrl(result.notion_url);
      } else {
        setNotionError(result.error_message ?? "Notion save failed");
      }
    } catch (err) {
      setNotionError(errorMessage(err, "Notion save failed"));
    } finally {
      setBusy(null);
    }
  }

  if (loading) {
    return (
      <main>
        <p>Loading article…</p>
      </main>
    );
  }

  if (!article) {
    return (
      <main>
        <p role="alert" className="error">
          {error ?? "Article not found"}
        </p>
        <p>
          <Link href="/">Back to the queue</Link>
        </p>
      </main>
    );
  }

  const warning = captureWarning(article.capture_status);
  const title = articleTitle(article.title, article.canonical_url);

  return (
    <main>
      <p>
        <Link href="/">Queue</Link>
      </p>
      <h1>{title}</h1>
      <p className="meta">
        <span>{article.source?.name ?? "Manual URL"}</span>
        <span>{article.source?.priority === "high" ? "High priority" : "Normal priority"}</span>
        <span>{formatPublished(article.published_at)}</span>
        {article.author ? <span>{article.author}</span> : null}
      </p>
      {article.canonical_url ? (
        <p>
          <a href={article.canonical_url} target="_blank" rel="noreferrer">
            Original article
          </a>
        </p>
      ) : null}
      <TriageFlagButtons articleId={article.id} flags={article} onChange={applyFlags} />

      <section className="section">
        <h2>Captured text</h2>
        <CaptureBadge status={article.capture_status} note={article.capture_note} />
        <pre className={article.capture_status === "full" ? "extract" : "extract extract-incomplete"}>
          {article.extracted_text.trim()
            ? article.extracted_text
            : "No article text was captured."}
        </pre>
      </section>

      <section className="section">
        <h2>Summary</h2>
        <button type="button" onClick={() => void writeSummary()} disabled={busy !== null}>
          Write TL;DR
        </button>
        {summaryError ? (
          <p role="alert" className="error">
            {summaryError}
          </p>
        ) : null}
        {article.summary ? (
          <div className="summary">
            <p className="summary-label">Summary</p>
            {warning ? <p className="capture-warning">{warning} The summary covers this incomplete text.</p> : null}
            <p>{article.summary.body}</p>
          </div>
        ) : (
          <p>No summary yet.</p>
        )}
      </section>

      <section className="section">
        <h2>Notes</h2>
        <form className="stack" onSubmit={(event) => void persistNotes(event)}>
          <label htmlFor="notes">Personal notes</label>
          <textarea id="notes" value={notes} onChange={(event) => setNotes(event.target.value)} />
          <button type="submit" disabled={busy !== null}>
            Save notes
          </button>
        </form>
        {notesStatus ? <p aria-live="polite">{notesStatus}</p> : null}
      </section>

      <section className="section">
        <h2>Chat</h2>
        {messages.length === 0 ? <p>No messages yet.</p> : null}
        <div className="messages">
          {messages.map((message) => (
            <article key={message.id} className="message">
              <p className="who">
                {message.origin === "user" ? "You" : message.origin === "source" ? "Source" : "Assistant"}
              </p>
              <p>{message.body}</p>
            </article>
          ))}
        </div>
        <form className="stack" onSubmit={(event) => void submitChat(event)}>
          <label htmlFor="chat">Message</label>
          <textarea id="chat" value={chat} onChange={(event) => setChat(event.target.value)} />
          <button type="submit" disabled={busy !== null || !chat.trim()}>
            Send
          </button>
        </form>
        {chatError ? (
          <p role="alert" className="error">
            {chatError}
          </p>
        ) : null}
      </section>

      <section className="section">
        <h2>LinkedIn draft</h2>
        <p>Copy only. This screen does not publish or schedule the post.</p>
        <div className="row">
          <button type="button" onClick={() => void generateDraft()} disabled={busy !== null}>
            Generate draft
          </button>
          <button type="button" onClick={() => void persistDraft()} disabled={busy !== null}>
            Save draft
          </button>
          <button type="button" onClick={() => void copyDraft()} disabled={!draft}>
            Copy
          </button>
        </div>
        <label className="stack" htmlFor="draft">
          Draft
          <textarea id="draft" value={draft} onChange={(event) => setDraft(event.target.value)} />
        </label>
        {draftStatus ? <p aria-live="polite">{draftStatus}</p> : null}
      </section>

      <section className="section">
        <h2>Notion</h2>
        <button type="button" onClick={() => void notionSave()} disabled={busy !== null}>
          Save to Notion
        </button>
        {notionUrl ? (
          <p>
            Saved to Notion:{" "}
            <a href={notionUrl} target="_blank" rel="noreferrer">
              {notionUrl}
            </a>
          </p>
        ) : null}
        {notionError ? (
          <p role="alert" className="error">
            {notionError}
          </p>
        ) : null}
      </section>
    </main>
  );
}
