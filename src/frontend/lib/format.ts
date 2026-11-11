export function formatPublished(value: string | null): string {
  if (!value) return "No publication date";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export function articleTitle(title: string, canonicalUrl: string): string {
  const trimmed = title.trim();
  return trimmed || canonicalUrl || "Untitled";
}
