import type { ClaimStatus } from "@/shared/api/types"

export const CLAIM_STATUSES: Array<{ value: ClaimStatus; label: string }> = [
  { value: "MANUAL_REVIEW", label: "In review" },
  { value: "DOCS_PENDING", label: "Documents needed" },
  { value: "SENIOR_REVIEW", label: "Senior review" },
  { value: "CUSTOMER_CONFIRMATION_PENDING", label: "Your decision needed" },
  { value: "FAST_TRACK_APPROVED", label: "Approved · fast track" },
  { value: "APPROVED", label: "Approved" },
  { value: "SETTLED", label: "Settled" },
  { value: "REJECTED", label: "Not payable" },
  { value: "REJECT_RECOMMENDED", label: "Rejection recommended" },
  { value: "AUTO_CLOSED", label: "Closed" },
]

export function statusOptionLabel(status: ClaimStatus): string {
  return CLAIM_STATUSES.find((option) => option.value === status)?.label ?? status
}
