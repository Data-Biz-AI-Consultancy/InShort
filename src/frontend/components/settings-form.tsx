"use client";

import { useEffect, useState, type FormEvent } from "react";

import { exportJson, getSettings, saveSettings } from "@/lib/api";
import { errorMessage } from "@/lib/normalize";
import { EMPTY_SETTINGS, type SettingsValues } from "@/lib/types";

const FIELDS: { key: keyof SettingsValues; label: string; multiline?: boolean }[] = [
  { key: "ollama_base_url", label: "Ollama base URL" },
  { key: "ollama_api_key", label: "Ollama API key" },
  { key: "ollama_model", label: "Ollama model" },
  { key: "include_instructions", label: "Include instructions", multiline: true },
  { key: "skip_instructions", label: "Skip instructions", multiline: true },
  { key: "notion_token", label: "Notion token" },
  { key: "notion_database_id", label: "Notion database id" },
];

export function SettingsForm() {
  const [values, setValues] = useState<SettingsValues>(EMPTY_SETTINGS);
  const [loaded, setLoaded] = useState(false);
  const [saving, setSaving] = useState(false);
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    getSettings()
      .then((next) => {
        if (!cancelled) setValues(next);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(errorMessage(err, "Could not load settings"));
      })
      .finally(() => {
        if (!cancelled) setLoaded(true);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  function update(key: keyof SettingsValues, value: string) {
    setValues((current) => ({ ...current, [key]: value }));
  }

  async function persist(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setStatus(null);
    setError(null);
    try {
      setValues(await saveSettings(values));
      setStatus("Settings saved");
    } catch (err) {
      setError(errorMessage(err, "Could not save settings"));
    } finally {
      setSaving(false);
    }
  }

  async function downloadExport() {
    setStatus(null);
    setError(null);
    try {
      const payload = await exportJson();
      const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
      const objectUrl = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = objectUrl;
      link.download = "inshort-export.json";
      link.click();
      URL.revokeObjectURL(objectUrl);
      setStatus("Export downloaded");
    } catch (err) {
      setError(errorMessage(err, "Could not download the export"));
    }
  }

  return (
    <main>
      <h1>Settings</h1>
      <form className="stack settings" onSubmit={(event) => void persist(event)}>
        {FIELDS.map((field) => (
          <label key={field.key} className="field" htmlFor={field.key}>
            {field.label}
            {field.multiline ? (
              <textarea
                id={field.key}
                value={values[field.key]}
                onChange={(event) => update(field.key, event.target.value)}
              />
            ) : (
              <input
                id={field.key}
                type={field.key === "ollama_api_key" || field.key === "notion_token" ? "password" : "text"}
                autoComplete="off"
                value={values[field.key]}
                onChange={(event) => update(field.key, event.target.value)}
              />
            )}
          </label>
        ))}
        <div className="row">
          <button type="submit" disabled={!loaded || saving}>
            Save settings
          </button>
          <button type="button" onClick={() => void downloadExport()} disabled={saving}>
            Download JSON export
          </button>
        </div>
      </form>
      {status ? <p aria-live="polite">{status}</p> : null}
      {error ? (
        <p role="alert" className="error">
          {error}
        </p>
      ) : null}
    </main>
  );
}
