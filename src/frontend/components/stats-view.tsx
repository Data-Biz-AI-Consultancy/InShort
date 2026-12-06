"use client";

import { useEffect, useState } from "react";

import { errorMessage, exportJson, getStats } from "@/lib/api";
import { formatRatio } from "@/lib/format";
import type { Preference, VaultStats } from "@/lib/types";

export function StatsView() {
  const [stats, setStats] = useState<VaultStats | null>(null);
  const [minPreference, setMinPreference] = useState<Preference | "">("");
  const [limit, setLimit] = useState("");
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const row = await getStats();
        if (!cancelled) {
          setStats(row);
          setStatus("");
        }
      } catch (error) {
        if (!cancelled) setStatus(errorMessage(error, "Failed to load stats"));
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  async function onExport() {
    setBusy(true);
    setStatus("Exporting…");
    try {
      const payload = await exportJson({
        min_preference: minPreference || undefined,
        limit: limit ? Number(limit) : undefined,
      });
      const blob = new Blob([JSON.stringify(payload, null, 2)], {
        type: "application/json",
      });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = "inshort-export.json";
      anchor.click();
      URL.revokeObjectURL(url);
      setStatus(
        `Exported ${payload.articles.length} articles / ${payload.sources.length} sources`,
      );
    } catch (error) {
      setStatus(errorMessage(error, "Export failed"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <main>
      <h1>Stats</h1>
      <p className="lede">
        Per-source quality and JSON export. High-level KPIs live on{" "}
        <a href="/">Overview</a>.
      </p>

      <p className="status">{status}</p>

      {stats ? (
        <div className="surface" style={{ marginBottom: "2.5rem" }}>
          <h2>By source</h2>
          {stats.sources.length === 0 ? (
            <p className="empty">No source stats yet.</p>
          ) : (
            <table className="table">
              <thead>
                <tr>
                  <th>Source</th>
                  <th>Total</th>
                  <th>Signal</th>
                  <th>Gold</th>
                  <th>Noise</th>
                  <th>Quality</th>
                </tr>
              </thead>
              <tbody>
                {stats.sources.map((row) => (
                  <tr key={`${row.source_id ?? "none"}-${row.name ?? "manual"}`}>
                    <td>{row.name || "Manual / unlinked"}</td>
                    <td>{row.total_articles}</td>
                    <td>{row.signal_count}</td>
                    <td>{row.gold_count}</td>
                    <td>{row.noise_count}</td>
                    <td>{formatRatio(row.quality)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      ) : null}

      <section className="surface stack">
        <h2>Export</h2>
        <p className="meta">Default export excludes noise. Tier filter: noise &lt; signal &lt; gold.</p>
        <div className="filters">
          <div className="field">
            <label htmlFor="min">Min preference</label>
            <select
              id="min"
              value={minPreference}
              onChange={(event) => setMinPreference(event.target.value as Preference | "")}
            >
              <option value="">Default (signal + gold)</option>
              <option value="signal">Signal + gold</option>
              <option value="gold">Gold only</option>
              <option value="noise">Include noise</option>
            </select>
          </div>
          <div className="field">
            <label htmlFor="limit">Limit</label>
            <input
              id="limit"
              type="number"
              min={1}
              value={limit}
              onChange={(event) => setLimit(event.target.value)}
              placeholder="Optional"
            />
          </div>
        </div>
        <div>
          <button type="button" className="btn-primary" disabled={busy} onClick={onExport}>
            Download JSON
          </button>
        </div>
      </section>
    </main>
  );
}
