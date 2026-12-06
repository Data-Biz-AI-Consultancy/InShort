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
      <p className="lede">High-level vault briefing — sources, channels, and review load.</p>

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
                  <a href="/triage">Open triage</a>
                </div>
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
            <h2>Ingest channels</h2>
            <p className="meta" style={{ marginBottom: "1rem" }}>
              Only RSS is live today. Planned channels stay listed so the map stays honest.
            </p>
            <ul className="channel-list">
              {overview.channels.map((channel) => (
                <li key={channel.id} className="channel-row">
                  <span>{channel.label}</span>
                  <span
                    className={
                      channel.status === "active" ? "channel-status active" : "channel-status"
                    }
                  >
                    {channel.status}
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
