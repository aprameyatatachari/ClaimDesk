const inr = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 0,
})

export function formatInr(value: number): string {
  return inr.format(value)
}

export function formatDate(value: string): string {
  const datePart = value.split("T")[0]
  const [year, month, day] = datePart.split("-").map(Number)
  if (!year || !month || !day) return value
  return new Intl.DateTimeFormat("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(new Date(Date.UTC(year, month - 1, day)))
}

export function formatDateTime(value: string): string {
  const [datePart, timePart = ""] = value.split("T")
  const date = formatDate(datePart)
  if (!timePart) return date
  const [hours = "0", minutes = "0"] = timePart.slice(0, 5).split(":")
  const hour = Number(hours)
  const suffix = hour >= 12 ? "pm" : "am"
  const displayHour = hour % 12 === 0 ? 12 : hour % 12
  return `${date}, ${displayHour}:${minutes} ${suffix}`
}

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export function initials(name: string): string {
  return name.trim().charAt(0).toUpperCase()
}

export type StatusTone = "success" | "warning" | "danger" | "info" | "neutral"

const STATUS_LABELS: Record<string, string> = {
  MANUAL_REVIEW: "In review",
  DOCS_PENDING: "Documents needed",
  SENIOR_REVIEW: "Senior review",
  CUSTOMER_CONFIRMATION_PENDING: "Your decision needed",
  FAST_TRACK_APPROVED: "Approved",
  APPROVED: "Approved",
  SETTLED: "Settled",
  REJECTED: "Not payable",
  REJECT_RECOMMENDED: "Rejection recommended",
  AUTO_CLOSED: "Closed",
}

export function statusLabel(status: string): string {
  return STATUS_LABELS[status] ?? status.replaceAll("_", " ").toLowerCase()
}

export function statusTone(status: string): StatusTone {
  switch (status) {
    case "SETTLED":
    case "APPROVED":
    case "FAST_TRACK_APPROVED":
      return "success"
    case "DOCS_PENDING":
    case "CUSTOMER_CONFIRMATION_PENDING":
      return "warning"
    case "REJECTED":
    case "REJECT_RECOMMENDED":
      return "danger"
    case "MANUAL_REVIEW":
    case "SENIOR_REVIEW":
      return "info"
    default:
      return "neutral"
  }
}

export function statusToneClass(status: string): string {
  const tone = statusTone(status)
  if (tone === "success") return "border-success/25 bg-success-soft text-success"
  if (tone === "warning") return "border-warning/25 bg-warning-soft text-warning"
  if (tone === "danger") return "border-destructive/25 bg-destructive/10 text-destructive"
  if (tone === "info") return "border-info/25 bg-info-soft text-info"
  return "border-border bg-muted text-muted-foreground"
}
