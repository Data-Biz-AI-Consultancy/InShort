/**
 * Session-scoped Ollama API key vault (PBKDF2 + AES-GCM in sessionStorage).
 * Protects against casual inspection of storage; not safe against XSS reading sessionStorage.
 */

export const OLLAMA_WRAP_STORAGE_KEY = "inshort.ollama_wrap.v1";
export const OLLAMA_CIPHER_STORAGE_KEY = "inshort.ollama_api_key.v1";

const PBKDF2_ITERATIONS = 100_000;

let sessionPlaintext: string | null = null;

function assertBrowser(): void {
  if (typeof window === "undefined" || !window.crypto?.subtle) {
    throw new Error("Web Crypto is not available.");
  }
}

function bytesToBase64(bytes: Uint8Array): string {
  let binary = "";
  for (let i = 0; i < bytes.length; i += 1) {
    binary += String.fromCharCode(bytes[i]!);
  }
  return btoa(binary);
}

function base64ToBytes(b64: string): Uint8Array<ArrayBuffer> {
  const binary = atob(b64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i += 1) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes;
}

/** Copy into a concrete ArrayBuffer view for Web Crypto BufferSource typing. */
function toBufferSource(bytes: Uint8Array): Uint8Array<ArrayBuffer> {
  const copy = new Uint8Array(bytes.byteLength);
  copy.set(bytes);
  return copy;
}

function getOrCreateWrapSecret(): Uint8Array<ArrayBuffer> {
  const existing = sessionStorage.getItem(OLLAMA_WRAP_STORAGE_KEY);
  if (existing) {
    return base64ToBytes(existing);
  }
  const secret = toBufferSource(crypto.getRandomValues(new Uint8Array(32)));
  sessionStorage.setItem(OLLAMA_WRAP_STORAGE_KEY, bytesToBase64(secret));
  return secret;
}

async function deriveAesKey(
  wrapSecret: Uint8Array,
  salt: Uint8Array,
): Promise<CryptoKey> {
  const keyMaterial = await crypto.subtle.importKey(
    "raw",
    toBufferSource(wrapSecret),
    "PBKDF2",
    false,
    ["deriveKey"],
  );
  return crypto.subtle.deriveKey(
    {
      name: "PBKDF2",
      salt: toBufferSource(salt),
      iterations: PBKDF2_ITERATIONS,
      hash: "SHA-256",
    },
    keyMaterial,
    { name: "AES-GCM", length: 256 },
    false,
    ["encrypt", "decrypt"],
  );
}

export function hasStoredOllamaKey(): boolean {
  if (typeof sessionStorage === "undefined") return false;
  return Boolean(sessionStorage.getItem(OLLAMA_CIPHER_STORAGE_KEY));
}

export async function saveOllamaApiKey(plaintext: string): Promise<void> {
  assertBrowser();
  const trimmed = plaintext.trim();
  if (!trimmed) {
    clearOllamaApiKey();
    return;
  }
  const wrapSecret = getOrCreateWrapSecret();
  const salt = toBufferSource(crypto.getRandomValues(new Uint8Array(16)));
  const iv = toBufferSource(crypto.getRandomValues(new Uint8Array(12)));
  const aesKey = await deriveAesKey(wrapSecret, salt);
  const ciphertext = await crypto.subtle.encrypt(
    { name: "AES-GCM", iv },
    aesKey,
    new TextEncoder().encode(trimmed),
  );
  sessionStorage.setItem(
    OLLAMA_CIPHER_STORAGE_KEY,
    JSON.stringify({
      iv: bytesToBase64(iv),
      salt: bytesToBase64(salt),
      ct: bytesToBase64(new Uint8Array(ciphertext)),
    }),
  );
  sessionPlaintext = trimmed;
}

export async function loadOllamaApiKey(): Promise<string | null> {
  assertBrowser();
  if (sessionPlaintext) return sessionPlaintext;
  const raw = sessionStorage.getItem(OLLAMA_CIPHER_STORAGE_KEY);
  const wrapRaw = sessionStorage.getItem(OLLAMA_WRAP_STORAGE_KEY);
  if (!raw || !wrapRaw) return null;
  try {
    const parsed = JSON.parse(raw) as { iv: string; salt: string; ct: string };
    const wrapSecret = base64ToBytes(wrapRaw);
    const aesKey = await deriveAesKey(wrapSecret, base64ToBytes(parsed.salt));
    const plainBuf = await crypto.subtle.decrypt(
      { name: "AES-GCM", iv: toBufferSource(base64ToBytes(parsed.iv)) },
      aesKey,
      toBufferSource(base64ToBytes(parsed.ct)),
    );
    sessionPlaintext = new TextDecoder().decode(plainBuf);
    return sessionPlaintext;
  } catch {
    clearOllamaApiKey();
    return null;
  }
}

export function clearOllamaApiKey(): void {
  if (typeof sessionStorage !== "undefined") {
    sessionStorage.removeItem(OLLAMA_CIPHER_STORAGE_KEY);
    sessionStorage.removeItem(OLLAMA_WRAP_STORAGE_KEY);
  }
  sessionPlaintext = null;
}

/** Test-only reset of in-memory cache. */
export function _resetOllamaKeySessionCache(): void {
  sessionPlaintext = null;
}