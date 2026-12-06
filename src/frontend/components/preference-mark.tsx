import type { Preference } from "@/lib/types";

export function PreferenceMark({ preference }: { preference: Preference | null }) {
  if (preference === "gold") return <span className="mark-gold">Gold</span>;
  if (preference === "useful") return <span className="mark-useful">Useful</span>;
  if (preference === "not_useful") {
    return <span className="mark-not-useful">Not useful</span>;
  }
  return <span className="mark-not-useful">Unrated</span>;
}
