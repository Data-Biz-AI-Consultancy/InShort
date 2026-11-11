"use client";

import { useState } from "react";

import { patchArticle } from "@/lib/api";
import { errorMessage } from "@/lib/normalize";
import type { TriageFlags } from "@/lib/types";

const FIELDS = [
  ["opened", "Open"],
  ["skipped", "Skip"],
  ["save_worthy", "Save-worthy"],
  ["share_worthy", "Share-worthy"],
] as const;

export function TriageFlagButtons({
  articleId,
  flags,
  onChange,
}: {
  articleId: number | string;
  flags: TriageFlags;
  onChange: (flags: Partial<TriageFlags>) => void;
}) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function toggle(key: keyof TriageFlags) {
    setPending(true);
    setError(null);
    try {
      const updated = await patchArticle(articleId, { [key]: !flags[key] });
      onChange(updated);
    } catch (err) {
      setError(errorMessage(err, "Could not update that flag"));
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="triage">
      <div className="row" role="group" aria-label="Triage">
        {FIELDS.map(([key, label]) => (
          <button
            key={key}
            type="button"
            aria-pressed={flags[key]}
            disabled={pending}
            onClick={() => toggle(key)}
          >
            {label}
          </button>
        ))}
      </div>
      {error ? (
        <p role="alert" className="error">
          {error}
        </p>
      ) : null}
    </div>
  );
}
