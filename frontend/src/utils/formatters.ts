export function formatIST(isoString: string | null | undefined): string {
  if (!isoString) return "No data";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return "Invalid date";
  return new Intl.DateTimeFormat("en-IN", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "short",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  }).format(date) + " IST";
}

export function formatShortTimeIST(isoString: string | null | undefined): string {
  if (!isoString) return "--:--";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return "--:--";
  return new Intl.DateTimeFormat("en-IN", {
    timeZone: "Asia/Kolkata",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  }).format(date);
}

export function formatMetric(
  value: number | null | undefined,
  unit: string,
  decimals = 1,
  missingLabel = "No data"
): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return missingLabel;
  }
  return `${value.toFixed(decimals)} ${unit}`;
}

export function getHealthColor(score: number | null | undefined): string {
  if (score === null || score === undefined) return "#64748b";
  if (score >= 90) return "#10b981";
  if (score >= 75) return "#38bdf8";
  if (score >= 50) return "#f59e0b";
  return "#ef4444";
}

export function getConditionBadgeClass(condition: string | null | undefined): string {
  switch (condition) {
    case "NORMAL":
    case "ONLINE":
    case "Low":
      return "bg-emerald-500/15 text-emerald-400 border-emerald-500/30";
    case "WARNING":
    case "Moderate":
      return "bg-amber-500/15 text-amber-400 border-amber-500/30";
    case "CRITICAL":
    case "High":
    case "Critical":
      return "bg-red-500/15 text-red-400 border-red-500/30";
    default:
      return "bg-slate-500/15 text-slate-400 border-slate-600/40";
  }
}

export function triggerBlobDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}
