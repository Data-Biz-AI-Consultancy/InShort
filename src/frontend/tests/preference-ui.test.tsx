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

    rerender(<PreferenceMark preference="signal" />);
    expect(screen.getByText("Signal")).toHaveClass("mark-signal");

    rerender(<PreferenceMark preference="noise" />);
    expect(screen.getByText("Noise")).toHaveClass("mark-noise");

    rerender(<PreferenceMark preference={null} />);
    expect(screen.getByText("Unrated")).toHaveClass("mark-noise");
  });
});

describe("PreferenceControls", () => {
  it("marks the active preference and calls onPrefer", () => {
    const onPrefer = vi.fn();
    render(<PreferenceControls value="signal" onPrefer={onPrefer} />);
    expect(screen.getByRole("button", { name: "Signal" })).toHaveClass("is-active");
    fireEvent.click(screen.getByRole("button", { name: "Gold" }));
    expect(onPrefer).toHaveBeenCalledWith("gold");
  });

  it("disables controls when requested", () => {
    render(<PreferenceControls disabled onPrefer={() => undefined} />);
    for (const label of ["Signal", "Gold", "Noise"]) {
      expect(screen.getByRole("button", { name: label })).toBeDisabled();
    }
  });
});