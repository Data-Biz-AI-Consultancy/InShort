"use client";

import type { Preference } from "@/lib/types";

const OPTIONS: { value: Preference; label: string }[] = [
  { value: "useful", label: "Useful" },
  { value: "gold", label: "Gold" },
  { value: "not_useful", label: "Not useful" },
];

type Props = {
  value?: Preference | null;
  disabled?: boolean;
  onPrefer: (preference: Preference) => void;
};

export function PreferenceControls({ value = null, disabled, onPrefer }: Props) {
  return (
    <div className="row" role="group" aria-label="Preference">
      {OPTIONS.map((option) => (
        <button
          key={option.value}
          type="button"
          className={`btn-prefer${value === option.value ? " is-active" : ""}`}
          data-preference={option.value}
          disabled={disabled}
          onClick={() => onPrefer(option.value)}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}
