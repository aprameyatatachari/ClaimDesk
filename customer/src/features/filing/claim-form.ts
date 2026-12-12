import type { ClaimCreateRequest, ClaimType, DocumentType, PartType } from "@/shared/api/types"

export interface EstimateDraftLine {
  id: string
  item: string
  partType: PartType
  /** Whole rupees as typed, converted to a number on submit. */
  amount: string
}

export interface ClaimDraft {
  claimType: ClaimType
  incidentDate: string
  description: string
  garageId: string
  driverHadValidLicence: boolean
  alcoholInvolved: boolean
  commercialUse: boolean
  documents: DocumentType[]
  estimate: EstimateDraftLine[]
}

export const MAX_ESTIMATE_LINES = 30

export function newEstimateLine(partType: PartType = "metal"): EstimateDraftLine {
  return {
    id: crypto.randomUUID(),
    item: "",
    partType,
    amount: "",
  }
}

export function emptyDraft(): ClaimDraft {
  return {
    claimType: "accident",
    incidentDate: "",
    description: "",
    garageId: "",
    driverHadValidLicence: true,
    alcoholInvolved: false,
    commercialUse: false,
    documents: [],
    estimate: [],
  }
}

export function estimateTotalInr(lines: EstimateDraftLine[]): number {
  return lines.reduce((total, line) => {
    const amount = Number(line.amount)
    return total + (Number.isFinite(amount) && amount > 0 ? Math.round(amount) : 0)
  }, 0)
}

/** The estimate is only relevant when the customer can share a repair estimate. */
export function showsRepairEstimate(draft: ClaimDraft): boolean {
  return draft.claimType !== "theft" && draft.documents.includes("REPAIR_ESTIMATE")
}

export interface DraftValidation {
  incidentDate?: string
  description?: string
  garageId?: string
  estimate?: string
  documents?: string[]
}

export function validateDraft(draft: ClaimDraft, latestDate: string): DraftValidation {
  const errors: DraftValidation = {}

  if (!draft.incidentDate) {
    errors.incidentDate = "Choose the date the incident happened."
  } else if (draft.incidentDate > latestDate) {
    errors.incidentDate = "The incident date cannot be in the future."
  }

  if (draft.description.trim().length < 10) {
    errors.description = "Describe the damage in at least 10 characters."
  }

  if (draft.claimType !== "theft" && !draft.garageId) {
    errors.garageId = "Choose the garage handling the repair."
  }

  if (!showsRepairEstimate(draft)) {
    return errors
  }

  const incomplete = draft.estimate.some((line) => {
    const hasAmount = line.amount.trim().length > 0
    return (hasAmount && !line.item.trim()) || (!hasAmount && line.item.trim().length > 0)
  })
  if (incomplete) {
    errors.estimate = "Each estimate line needs both an item and an amount."
  }

  return errors
}

export function draftToPayload(draft: ClaimDraft): ClaimCreateRequest {
  const isTheft = draft.claimType === "theft"
  return {
    garage_id: isTheft ? null : draft.garageId,
    claim_type: draft.claimType,
    incident_date: draft.incidentDate,
    description: draft.description.trim(),
    declarations: {
      driver_had_valid_licence: draft.driverHadValidLicence,
      alcohol_involved: draft.alcoholInvolved,
      commercial_use: draft.commercialUse,
      cause: null,
    },
    documents_submitted: draft.documents.filter((document) => document !== "PHOTOS"),
    estimate: showsRepairEstimate(draft)
      ? draft.estimate
          .filter((line) => line.item.trim() && line.amount.trim())
          .map((line) => ({
            item: line.item.trim(),
            part_type: line.partType,
            amount_inr: Math.max(0, Math.round(Number(line.amount))),
          }))
      : [],
  }
}
