import type { CaptureStatus } from "@/lib/types";

const LABELS: Record<CaptureStatus, string> = {
  full: "Full capture",
  partial: "Partial capture",
  failed: "Failed capture",
};

export function captureWarning(status: CaptureStatus): string | null {
  if (status === "partial") return "Partial capture. This extract is not the full article.";
  if (status === "failed") return "Capture failed. No full article was saved.";
  return null;
}

export function CaptureBadge({
  status,
  note,
}: {
  status: CaptureStatus;
  note: string;
}) {
  const warning = captureWarning(status);
  return (
    <div className="capture">
      <span className={`badge capture-${status}`}>{LABELS[status]}</span>
      {warning ? <p className="capture-warning">{warning}</p> : null}
      {note.trim() ? <p className="capture-note">{note}</p> : null}
    </div>
  );
}
