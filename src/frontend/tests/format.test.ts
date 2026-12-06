import { describe, expect, it } from "vitest";
import { articleTitle, formatPct, formatPublished, formatRatio } from "@/lib/format";

describe("format helpers", () => {
  it("formats published dates and falls back for invalid values", () => {
    expect(formatPublished(null)).toBe("No publication date");
    expect(formatPublished("not-a-date")).toBe("not-a-date");
    expect(formatPublished("2024-01-15T12:00:00.000Z")).toMatch(/2024/);
  });

  it("trims titles and formats percentages/ratios", () => {
    expect(articleTitle("  Hello  ")).toBe("Hello");
    expect(articleTitle("   ")).toBe("Untitled");
    expect(formatPct(40)).toBe("40%");
    expect(formatPct(40.5)).toBe("40.5%");
    expect(formatRatio(0.5)).toBe("0.50");
  });
});
