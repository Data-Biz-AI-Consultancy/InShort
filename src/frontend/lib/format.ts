export function formatPublished(value: string | null): string {
  if (!value) return "No publication date";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export function articleTitle(title: string, fallback = "Untitled"): string {
  const trimmed = title.trim();
  return trimmed || fallback;
}

export function formatPct(value: number): string {
  return `${value.toFixed(value % 1 === 0 ? 0 : 1)}%`;
}

export function formatRatio(value: number): string {
  return value.toFixed(2);
}
