/** @vitest-environment jsdom */
import "@testing-library/jest-dom/vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { PreferenceControls } from "@/components/preference-controls";
import { PreferenceMark } from "@/components/preference-mark";

afterEach(() => {
  cleanup();
});

describe("PreferenceMark", () => {
  it("renders preference labels", () => {
    const { rerender } = render(<PreferenceMark preference="gold" />);
    expect(screen.getByText("Gold")).toHaveClass("mark-gold");

    rerender(<PreferenceMark preference="useful" />);
    expect(screen.getByText("Useful")).toHaveClass("mark-useful");

    rerender(<PreferenceMark preference="not_useful" />);
    expect(screen.getByText("Not useful")).toHaveClass("mark-not-useful");

    rerender(<PreferenceMark preference={null} />);
    expect(screen.getByText("Unrated")).toHaveClass("mark-not-useful");
  });
});

describe("PreferenceControls", () => {
  it("marks the active preference and calls onPrefer", () => {
    const onPrefer = vi.fn();
    render(<PreferenceControls value="useful" onPrefer={onPrefer} />);
    expect(screen.getByRole("button", { name: "Useful" })).toHaveClass("is-active");
    fireEvent.click(screen.getByRole("button", { name: "Gold" }));
    expect(onPrefer).toHaveBeenCalledWith("gold");
  });

  it("disables controls when requested", () => {
    render(<PreferenceControls disabled onPrefer={() => undefined} />);
    for (const label of ["Useful", "Gold", "Not useful"]) {
      expect(screen.getByRole("button", { name: label })).toBeDisabled();
    }
  });
});
