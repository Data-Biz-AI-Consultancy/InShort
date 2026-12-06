"use client";

import { useEffect, useState } from "react";

import { errorMessage, getOverview } from "@/lib/api";
import { formatPct } from "@/lib/format";
import type { VaultOverview } from "@/lib/types";

export function OverviewView() {
  const [overview, setOverview] = useState<VaultOverview | null>(null);
  const [status, setStatus] = useState("");

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const row = await getOverview();
        if (!cancelled) {
          setOverview(row);
          setStatus("");
        }
      } catch (error) {
        if (!cancelled) setStatus(errorMessage(error, "Failed to load overview"));
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <main>
      <h1>Overview</h1>
      <p className="lede">High-level vault briefing — sources, publishers, and review load.</p>

      <p className="status">{status}</p>

      {overview ? (
        <div className="stack">
          <div className="surface">
            <h2>Now</h2>
            <div className="row" style={{ gap: "2rem", flexWrap: "wrap" }}>
              <div>
                <div className="meta">To review</div>
                <strong style={{ fontSize: "1.75rem" }}>{overview.to_review}</strong>
                <div className="meta">
                  Unrated ≤{overview.stale_after_days}d · <a href="/triage">Open triage</a>
                </div>
              </div>
              <div>
                <div className="meta">Stale</div>
                <strong style={{ fontSize: "1.75rem" }}>{overview.stale_count}</strong>
                <div className="meta">Unrated &gt;{overview.stale_after_days}d</div>
              </div>
              <div>
                <div className="meta">Processed</div>
                <strong style={{ fontSize: "1.75rem" }}>{overview.processed_count}</strong>
                <div className="meta">{formatPct(overview.processed_pct)} rated</div>
              </div>
              <div>
                <div className="meta">Read</div>
                <strong style={{ fontSize: "1.75rem" }}>{overview.read_count}</strong>
                <div className="meta">{formatPct(overview.read_pct)} opened</div>
              </div>
              <div>
                <div className="meta">Sources</div>
                <strong style={{ fontSize: "1.75rem" }}>
                  {overview.sources_enabled}
                  <span className="meta" style={{ fontSize: "1rem", fontWeight: 400 }}>
                    {" "}
                    / {overview.sources_total}
                  </span>
                </strong>
                <div className="meta">enabled / total</div>
              </div>
              <div>
                <div className="meta">Articles</div>
                <strong style={{ fontSize: "1.75rem" }}>{overview.total_articles}</strong>
              </div>
            </div>
          </div>

          <div className="surface">
            <h2>Source kinds</h2>
            <p className="meta" style={{ marginBottom: "1rem" }}>
              Publisher surfaces inferred from feed URLs. Still fetched as RSS under the hood.
            </p>
            <ul className="channel-list">
              {overview.source_kinds.map((kind) => (
                <li key={kind.id} className="channel-row">
                  <span>{kind.label}</span>
                  <span
                    className={
                      kind.source_count > 0 ? "channel-status active" : "channel-status"
                    }
                  >
                    {kind.source_count}
                  </span>
                </li>
              ))}
            </ul>
          </div>

          <div className="surface">
            <h2>Preference mix</h2>
            <div className="row" style={{ gap: "2rem", flexWrap: "wrap" }}>
              <div>
                <div className="meta">Signal</div>
                <strong style={{ fontSize: "1.75rem" }}>{formatPct(overview.signal_pct)}</strong>
                <div className="meta">{overview.signal_count} articles</div>
              </div>
              <div>
                <div className="meta">Noise</div>
                <strong style={{ fontSize: "1.75rem" }}>{formatPct(overview.noise_pct)}</strong>
                <div className="meta">{overview.noise_count} articles</div>
              </div>
              <div>
                <div className="meta">Gold</div>
                <strong style={{ fontSize: "1.75rem" }}>{formatPct(overview.gold_pct)}</strong>
                <div className="meta">{overview.gold_count} articles</div>
              </div>
              <div>
                <div className="meta">Stale</div>
                <strong style={{ fontSize: "1.75rem" }}>{formatPct(overview.stale_pct)}</strong>
                <div className="meta">{overview.stale_count} articles</div>
              </div>
            </div>
            <p className="meta" style={{ marginTop: "1rem" }}>
              Per-source quality lives on <a href="/stats">Stats</a>.
            </p>
          </div>
        </div>
      ) : null}
    </main>
  );
}
