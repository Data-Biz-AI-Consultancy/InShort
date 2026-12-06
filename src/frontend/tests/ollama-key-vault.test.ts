/** @vitest-environment jsdom */
import { afterEach, beforeEach, describe, expect, it } from "vitest";

import {
  OLLAMA_CIPHER_STORAGE_KEY,
  OLLAMA_WRAP_STORAGE_KEY,
  _resetOllamaKeySessionCache,
  clearOllamaApiKey,
  hasStoredOllamaKey,
  loadOllamaApiKey,
  saveOllamaApiKey,
} from "@/lib/ollama-key-vault";

describe("ollama-key-vault", () => {
  beforeEach(() => {
    sessionStorage.clear();
    _resetOllamaKeySessionCache();
  });

  afterEach(() => {
    sessionStorage.clear();
    _resetOllamaKeySessionCache();
  });

  it("round-trips encrypt and decrypt via sessionStorage", async () => {
    expect(hasStoredOllamaKey()).toBe(false);
    await saveOllamaApiKey("sk-test-ollama");
    expect(hasStoredOllamaKey()).toBe(true);
    expect(sessionStorage.getItem(OLLAMA_WRAP_STORAGE_KEY)).toBeTruthy();
    expect(sessionStorage.getItem(OLLAMA_CIPHER_STORAGE_KEY)).toBeTruthy();
    expect(sessionStorage.getItem(OLLAMA_CIPHER_STORAGE_KEY)).not.toContain("sk-test-ollama");

    _resetOllamaKeySessionCache();
    await expect(loadOllamaApiKey()).resolves.toBe("sk-test-ollama");
  });

  it("clears stored material", async () => {
    await saveOllamaApiKey("secret");
    clearOllamaApiKey();
    expect(hasStoredOllamaKey()).toBe(false);
    await expect(loadOllamaApiKey()).resolves.toBeNull();
  });
});