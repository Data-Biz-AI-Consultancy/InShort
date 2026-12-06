"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";

import {
  createApiKey,
  deleteApiKey,
  errorMessage,
  listApiKeys,
  revokeApiKey,
  rotateApiKey,
  testOllamaApiKey,
} from "@/lib/api";
import { formatPublished } from "@/lib/format";
import {
  clearOllamaApiKey,
  hasStoredOllamaKey,
  loadOllamaApiKey,
  saveOllamaApiKey,
} from "@/lib/ollama-key-vault";
import type { ApiKey } from "@/lib/types";

type IntegrationViewProps = {
  docsUrl: string;
};

export function IntegrationView({ docsUrl }: IntegrationViewProps) {
  const [status, setStatus] = useState("");
  const [flash, setFlash] = useState(false);

  const [ollamaKeyDraft, setOllamaKeyDraft] = useState("");
  const [ollamaKeySaved, setOllamaKeySaved] = useState(false);
  const [ollamaKeyBusy, setOllamaKeyBusy] = useState(false);

  const [keys, setKeys] = useState<ApiKey[]>([]);
  const [keyName, setKeyName] = useState("");
  const [keysBusy, setKeysBusy] = useState(false);
  const [revealedToken, setRevealedToken] = useState<string | null>(null);
  const [copyNote, setCopyNote] = useState("");

  const loadKeys = useCallback(async () => {
    const rows = await listApiKeys();
    setKeys(rows);
  }, []);

  useEffect(() => {
    setOllamaKeySaved(hasStoredOllamaKey());
  }, []);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        await loadKeys();
        if (!cancelled) setStatus("");
      } catch (error) {
        if (!cancelled) setStatus(errorMessage(error, "Failed to load API keys"));
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [loadKeys]);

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
      setFlash(true);
      setStatus(trimmed ? "Ollama API key saved for this tab" : "Ollama API key cleared");
    } catch (error) {
      setStatus(errorMessage(error, "Could not save Ollama API key"));
    } finally {
      setOllamaKeyBusy(false);
    }
  }

  function onClearOllamaKey() {
    clearOllamaApiKey();
    setOllamaKeyDraft("");
    setOllamaKeySaved(false);
    setFlash(true);
    setStatus("Ollama API key cleared");
  }

  async function onTestOllamaKey() {
    setOllamaKeyBusy(true);
    setStatus("Testing Ollama Cloud API key…");
    try {
      const draft = ollamaKeyDraft.trim();
      const key = draft || (await loadOllamaApiKey())?.trim() || undefined;
      const result = await testOllamaApiKey(key);
      setFlash(true);
      setStatus(result.message || (result.ok ? "Ollama Cloud API key works" : "Ollama key test failed"));
    } catch (error) {
      setStatus(errorMessage(error, "Could not verify Ollama API key"));
    } finally {
      setOllamaKeyBusy(false);
    }
  }

  async function onGenerateKey(event: FormEvent) {
    event.preventDefault();
    setKeysBusy(true);
    setCopyNote("");
    try {
      const created = await createApiKey(keyName.trim() || undefined);
      setRevealedToken(created.token);
      setKeyName("");
      await loadKeys();
      setFlash(true);
      setStatus("API key created — copy it now; it will not be shown again");
    } catch (error) {
      setStatus(errorMessage(error, "Could not create API key"));
    } finally {
      setKeysBusy(false);
    }
  }

  async function onCopyToken() {
    if (!revealedToken) return;
    try {
      await navigator.clipboard.writeText(revealedToken);
      setCopyNote("Copied");
    } catch {
      setCopyNote("Copy failed — select the token manually");
    }
  }

  function onDismissToken() {
    setRevealedToken(null);
    setCopyNote("");
  }

  async function onRevoke(id: number) {
    if (!window.confirm("Revoke this API key? Agents using it will stop authenticating.")) return;
    setKeysBusy(true);
    try {
      await revokeApiKey(id);
      await loadKeys();
      setFlash(true);
      setStatus("API key revoked");
    } catch (error) {
      setStatus(errorMessage(error, "Could not revoke API key"));
    } finally {
      setKeysBusy(false);
    }
  }

  async function onDelete(id: number) {
    if (!window.confirm("Permanently delete this API key? This cannot be undone.")) return;
    setKeysBusy(true);
    try {
      await deleteApiKey(id);
      await loadKeys();
      setFlash(true);
      setStatus("API key deleted");
    } catch (error) {
      setStatus(errorMessage(error, "Could not delete API key"));
    } finally {
      setKeysBusy(false);
    }
  }

  async function onRotate(id: number) {
    if (
      !window.confirm(
        "Rotate this API key? The current token stops working immediately. You'll get a new token to copy once.",
      )
    ) {
      return;
    }
    setKeysBusy(true);
    setCopyNote("");
    try {
      const rotated = await rotateApiKey(id);
      setRevealedToken(rotated.token);
      await loadKeys();
      setFlash(true);
      setStatus("API key rotated — copy the new token now; it will not be shown again");
    } catch (error) {
      setStatus(errorMessage(error, "Could not rotate API key"));
    } finally {
      setKeysBusy(false);
    }
  }

  const activeKeys = keys.filter((key) => !key.revoked_at);
  const revokedKeys = keys.filter((key) => key.revoked_at);

  return (
    <main>
      <h1>Integration</h1>
      <p className="lede">
        Ollama Cloud for executive briefs, agent Bearer keys, and API docs. The env bootstrap token
        stays server-side for the BFF and is never shown here.
      </p>

      <p className={`status${flash ? " flash" : ""}${status.toLowerCase().includes("fail") || status.toLowerCase().includes("could not") ? " error" : ""}`}>
        {status}
      </p>

      <section className="surface stack" style={{ marginBottom: "2rem" }}>
        <h2>Ollama Cloud</h2>
        <p className="meta">
          Tab-scoped key (encrypted in sessionStorage). Use Test before or after Save; Triage Executive
          summary loads the vault key automatically. Server <code>OLLAMA_API_KEY</code> remains an
          optional fallback when neither draft nor vault key is sent.
        </p>
        <div className="filters">
          <div className="field">
            <label htmlFor="ollama-key">API key</label>
            <input
              id="ollama-key"
              type="password"
              value={ollamaKeyDraft}
              autoComplete="off"
              spellCheck={false}
              disabled={ollamaKeyBusy}
              placeholder={ollamaKeySaved && !ollamaKeyDraft ? "••••••••" : "Paste Ollama Cloud key"}
              onChange={(event) => setOllamaKeyDraft(event.target.value)}
            />
          </div>
        </div>
        <div className="row" style={{ gap: "0.75rem", flexWrap: "wrap" }}>
          <button
            type="button"
            className="btn-secondary"
            disabled={ollamaKeyBusy}
            onClick={() => void onTestOllamaKey()}
          >
            Test
          </button>
          <button
            type="button"
            className="btn-primary"
            disabled={ollamaKeyBusy || !ollamaKeyDraft.trim()}
            onClick={() => void onSaveOllamaKey()}
          >
            Save key
          </button>
          {ollamaKeySaved ? (
            <button
              type="button"
              className="btn-ghost"
              disabled={ollamaKeyBusy}
              onClick={onClearOllamaKey}
            >
              Clear key
            </button>
          ) : null}
        </div>
      </section>

      <section className="surface stack" style={{ marginBottom: "2rem" }}>
        <h2>Agent API keys</h2>
        <p className="meta">
          Mint a Bearer token for Hermes or the CLI. Only one agent key is active at a time —
          generating a new one replaces the previous active key. The full token is shown once; only a
          prefix is stored for reference. Rotate reissues the secret; revoke disables; delete removes
          the row.
        </p>

        <form className="stack" onSubmit={(event) => void onGenerateKey(event)}>
          <div className="filters">
            <div className="field">
              <label htmlFor="key-name">Label (optional)</label>
              <input
                id="key-name"
                value={keyName}
                disabled={keysBusy}
                placeholder="agent"
                onChange={(event) => setKeyName(event.target.value)}
              />
            </div>
          </div>
          <div>
            <button type="submit" className="btn-primary" disabled={keysBusy}>
              Generate key
            </button>
          </div>
        </form>

        {revealedToken ? (
          <div className="surface stack" data-testid="revealed-token-panel">
            <div className="row" style={{ justifyContent: "space-between", flexWrap: "wrap", gap: "0.75rem" }}>
              <strong>Copy this token now</strong>
              <button type="button" className="btn-ghost quiet" onClick={onDismissToken}>
                Dismiss
              </button>
            </div>
            <code
              data-testid="revealed-token"
              style={{ overflowWrap: "anywhere", display: "block", fontSize: "0.875rem" }}
            >
              {revealedToken}
            </code>
            <div className="row" style={{ gap: "0.75rem", flexWrap: "wrap" }}>
              <button type="button" className="btn-secondary" onClick={() => void onCopyToken()}>
                Copy
              </button>
              {copyNote ? <span className="meta">{copyNote}</span> : null}
            </div>
          </div>
        ) : null}

        {activeKeys.length === 0 && revokedKeys.length === 0 ? (
          <p className="empty">No agent keys yet.</p>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>Key</th>
                <th>Created</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {activeKeys.map((key) => (
                <tr key={key.id}>
                  <td>
                    <strong>{key.name}</strong>
                    <div className="meta" style={{ fontFamily: "ui-monospace, monospace" }}>
                      {key.prefix}…
                    </div>
                  </td>
                  <td className="meta">{formatPublished(key.created_at || null)}</td>
                  <td>
                    <div className="table-actions">
                      <button
                        type="button"
                        className="btn-secondary"
                        disabled={keysBusy}
                        onClick={() => void onRotate(key.id)}
                      >
                        Rotate
                      </button>
                      <button
                        type="button"
                        className="btn-ghost"
                        disabled={keysBusy}
                        onClick={() => void onRevoke(key.id)}
                      >
                        Revoke
                      </button>
                      <button
                        type="button"
                        className="btn-danger"
                        disabled={keysBusy}
                        onClick={() => void onDelete(key.id)}
                      >
                        Delete
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {revokedKeys.map((key) => (
                <tr key={key.id} className="demoted">
                  <td>
                    <strong>{key.name}</strong>
                    <div className="meta" style={{ fontFamily: "ui-monospace, monospace" }}>
                      {key.prefix}… · revoked
                    </div>
                  </td>
                  <td className="meta">{formatPublished(key.created_at || null)}</td>
                  <td>
                    <div className="table-actions">
                      <button
                        type="button"
                        className="btn-danger"
                        disabled={keysBusy}
                        onClick={() => void onDelete(key.id)}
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
      </section>

      <section className="surface stack">
        <h2>API docs</h2>
        <p className="meta">
          Agents call <code>/api/*</code> with <code>Authorization: Bearer &lt;token&gt;</code> — either a
          minted key above or the server env bootstrap token. OpenAPI stays on Swagger.
        </p>
        <div>
          <a className="btn-secondary" href={docsUrl} target="_blank" rel="noopener noreferrer">
            Open Swagger
          </a>
        </div>
      </section>
    </main>
  );
}
