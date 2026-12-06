/** @vitest-environment jsdom */
import "@testing-library/jest-dom/vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const listApiKeys = vi.fn();
const createApiKey = vi.fn();
const revokeApiKey = vi.fn();
const rotateApiKey = vi.fn();
const deleteApiKey = vi.fn();

vi.mock("@/lib/api", () => ({
  listApiKeys: (...args: unknown[]) => listApiKeys(...args),
  createApiKey: (...args: unknown[]) => createApiKey(...args),
  revokeApiKey: (...args: unknown[]) => revokeApiKey(...args),
  rotateApiKey: (...args: unknown[]) => rotateApiKey(...args),
  deleteApiKey: (...args: unknown[]) => deleteApiKey(...args),
  testOllamaApiKey: vi.fn(),
  errorMessage: (error: unknown, fallback: string) =>
    error instanceof Error && error.message ? error.message : fallback,
}));

vi.mock("@/lib/ollama-key-vault", () => ({
  hasStoredOllamaKey: () => false,
  loadOllamaApiKey: vi.fn().mockResolvedValue(null),
  saveOllamaApiKey: vi.fn(),
  clearOllamaApiKey: vi.fn(),
}));

afterEach(() => {
  cleanup();
});

beforeEach(() => {
  listApiKeys.mockReset();
  createApiKey.mockReset();
  revokeApiKey.mockReset();
  rotateApiKey.mockReset();
  deleteApiKey.mockReset();
  listApiKeys.mockResolvedValue([]);
  vi.spyOn(window, "confirm").mockReturnValue(true);
});

describe("IntegrationView agent key reveal", () => {
  it("shows the full token once and clears it on dismiss", async () => {
    createApiKey.mockResolvedValue({
      id: 9,
      name: "agent",
      prefix: "abcd1234",
      created_at: "2026-03-06T10:00:00Z",
      revoked_at: null,
      token: "abcd1234-one-time-secret",
    });
    listApiKeys
      .mockResolvedValueOnce([])
      .mockResolvedValueOnce([
        {
          id: 9,
          name: "agent",
          prefix: "abcd1234",
          created_at: "2026-03-06T10:00:00Z",
          revoked_at: null,
        },
      ]);

    const { IntegrationView } = await import("@/components/integration-view");
    render(<IntegrationView docsUrl="http://localhost:8010/docs" />);

    await waitFor(() => expect(listApiKeys).toHaveBeenCalled());

    fireEvent.click(screen.getByRole("button", { name: "Generate key" }));

    await waitFor(() => {
      expect(screen.getByTestId("revealed-token")).toHaveTextContent("abcd1234-one-time-secret");
    });
    expect(screen.getByTestId("revealed-token-panel")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Dismiss" }));

    expect(screen.queryByTestId("revealed-token")).not.toBeInTheDocument();
    expect(screen.queryByText("abcd1234-one-time-secret")).not.toBeInTheDocument();
  });

  it("rotates an active key and reveals the new token once", async () => {
    rotateApiKey.mockResolvedValue({
      id: 4,
      name: "Hermes",
      prefix: "rotateme",
      created_at: "2026-03-06T10:00:00Z",
      revoked_at: null,
      token: "rotateme-new-secret-once",
    });
    listApiKeys
      .mockResolvedValueOnce([
        {
          id: 4,
          name: "Hermes",
          prefix: "oldprefix",
          created_at: "2026-03-06T10:00:00Z",
          revoked_at: null,
        },
      ])
      .mockResolvedValueOnce([
        {
          id: 4,
          name: "Hermes",
          prefix: "rotateme",
          created_at: "2026-03-06T10:00:00Z",
          revoked_at: null,
        },
      ]);

    const { IntegrationView } = await import("@/components/integration-view");
    render(<IntegrationView docsUrl="http://localhost:8010/docs" />);

    await waitFor(() => expect(screen.getByRole("button", { name: "Rotate" })).toBeInTheDocument());
    fireEvent.click(screen.getByRole("button", { name: "Rotate" }));

    await waitFor(() => {
      expect(rotateApiKey).toHaveBeenCalledWith(4);
      expect(screen.getByTestId("revealed-token")).toHaveTextContent("rotateme-new-secret-once");
    });
    expect(screen.getByText("rotateme…")).toBeInTheDocument();
  });
});
