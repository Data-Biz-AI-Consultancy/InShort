import type { Preference } from "@/lib/types";

export function PreferenceMark({ preference }: { preference: Preference | null }) {
  if (preference === "gold") return <span className="mark-gold">Gold</span>;
  if (preference === "signal") return <span className="mark-signal">Signal</span>;
  if (preference === "noise") {
    return <span className="mark-noise">Noise</span>;
  }
  return <span className="mark-noise">Unrated</span>;
}