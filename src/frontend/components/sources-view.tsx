"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";

import {
  createSource,
  deleteSource,
  errorMessage,
  listSources,
  patchSource,
  refreshSource,
} from "@/lib/api";
import { formatPublished } from "@/lib/format";
import { sourcesBusy } from "@/lib/normalize";
import type { Source, SourcePriority } from "@/lib/types";

const POLL_MS = 2000;

export function SourcesView() {
  const [sources, setSources] = useState<Source[]>([]);
  const [name, setName] = useState("");
  const [feedUrl, setFeedUrl] = useState("");
  const [priority, setPriority] = useState<SourcePriority>("normal");
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  const [polling, setPolling] = useState(false);

  const load = useCallback(async () => {
    const rows = await listSources();
    setSources(rows);
    return rows;
  }, []);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        await load();
        if (!cancelled) setStatus("");
      } catch (error) {
        if (!cancelled) setStatus(errorMessage(error, "Failed to load sources"));
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [load]);

  useEffect(() => {
    if (!polling) return;
    let cancelled = false;
    const tick = async () => {
      try {
        const rows = await load();
        if (cancelled) return;
        if (!sourcesBusy(rows)) {
          setPolling(false);
          setStatus("Ingest settled");
        }
      } catch (error) {
        if (!cancelled) {
          setPolling(false);
          setStatus(errorMessage(error, "Poll failed"));
        }
      }
    };
    void tick();
    const id = window.setInterval(() => void tick(), POLL_MS);
    return () => {
      cancelled = true;
      window.clearInterval(id);
    };
  }, [polling, load]);

  async function onAdd(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    try {
      await createSource({ name: name.trim(), feed_url: feedUrl.trim(), priority });
      setName("");
      setFeedUrl("");
      setPriority("normal");
      await load();
      setStatus("Source added");
    } catch (error) {
      setStatus(errorMessage(error, "Add source failed"));
    } finally {
      setBusy(false);
    }
  }

  async function onToggleEnabled(source: Source) {
    setBusy(true);
    try {
      await patchSource(source.id, { enabled: !source.enabled });
      await load();
    } catch (error) {
      setStatus(errorMessage(error, "Update failed"));
    } finally {
      setBusy(false);
    }
  }

  async function onPriority(source: Source, next: SourcePriority) {
    setBusy(true);
    try {
      await patchSource(source.id, { priority: next });
      await load();
    } catch (error) {
      setStatus(errorMessage(error, "Update failed"));
    } finally {
      setBusy(false);
    }
  }

  async function onRefreshOne(id: number) {
    setBusy(true);
    try {
      await refreshSource(id);
      setPolling(true);
      setStatus("Refreshing source…");
    } catch (error) {
      setStatus(errorMessage(error, "Refresh failed"));
    } finally {
      setBusy(false);
    }
  }

  async function onDelete(id: number) {
    if (!window.confirm("Delete this source? Articles keep their rows.")) return;
    setBusy(true);
    try {
      await deleteSource(id);
      await load();
      setStatus("Source deleted");
    } catch (error) {
      setStatus(errorMessage(error, "Delete failed"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <main>
      <h1>Sources</h1>
      <p className="lede">Register feeds, refresh selectively, watch ingest status.</p>

      <form className="surface stack" onSubmit={onAdd} style={{ marginBottom: "2rem" }}>
        <h2>Add source</h2>
        <div className="filters">
          <div className="field">
            <label htmlFor="name">Name</label>
            <input id="name" value={name} onChange={(event) => setName(event.target.value)} required />
          </div>
          <div className="field">
            <label htmlFor="feed">Feed URL</label>
            <input
              id="feed"
              value={feedUrl}
              onChange={(event) => setFeedUrl(event.target.value)}
              required
              placeholder="https://….substack.com/feed"
            />
          </div>
          <div className="field">
            <label htmlFor="priority">Priority</label>
            <select
              id="priority"
              value={priority}
              onChange={(event) => setPriority(event.target.value as SourcePriority)}
            >
              <option value="normal">Normal</option>
              <option value="high">High</option>
            </select>
          </div>
        </div>
        <div>
          <button type="submit" className="btn-primary" disabled={busy}>
            Add
          </button>
        </div>
      </form>

      <p className="status">{status}</p>

      {sources.length === 0 ? (
        <p className="empty">No sources yet.</p>
      ) : (
        <table className="table">
          <thead>
            <tr>
              <th>Source</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {sources.map((source) => (
              <tr key={source.id} className={source.enabled ? undefined : "demoted"}>
                <td>
                  <strong>{source.name}</strong>
                  <div className="meta">
                    {source.priority} · {source.enabled ? "enabled" : "disabled"}
                  </div>
                  <div className="meta" style={{ overflowWrap: "anywhere" }}>
                    {source.feed_url}
                  </div>
                </td>
                <td>
                  <div>{source.ingest_status}</div>
                  <div className="meta">{formatPublished(source.last_fetch_at)}</div>
                  {source.freshness_note ? <div className="meta">{source.freshness_note}</div> : null}
                </td>
                <td>
                  <div className="stack" style={{ gap: "0.5rem" }}>
                    <button
                      type="button"
                      className="btn-secondary"
                      disabled={busy || !source.enabled}
                      onClick={() => onRefreshOne(source.id)}
                    >
                      Refresh
                    </button>
                    <button
                      type="button"
                      className="btn-ghost"
                      disabled={busy}
                      onClick={() => onPriority(source, source.priority === "high" ? "normal" : "high")}
                    >
                      {source.priority === "high" ? "Set normal" : "Set high"}
                    </button>
                    <button
                      type="button"
                      className="btn-ghost"
                      disabled={busy}
                      onClick={() => onToggleEnabled(source)}
                    >
                      {source.enabled ? "Disable" : "Enable"}
                    </button>
                    <button
                      type="button"
                      className="btn-danger"
                      disabled={busy}
                      onClick={() => onDelete(source.id)}
                    >
                      Delete
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </main>
  );
}
