import type {
  ClaimStatus,
  ClaimUpdateRequest,
  NextActionOwner,
  OpsClaimDetail,
} from "@/shared/api/types"

/** Sentinel used by the select controls for "no next action". */
export const NO_ACTION = "__none"

export interface ReviewForm {
  status: ClaimStatus
  owner: string
  actionType: string
  actionText: string
  publicMessage: string
  internalNote: string
}

/**
 * Builds the PATCH body for a review update, including only fields that changed.
 * An empty object means the form has nothing to save.
 */
export function buildClaimUpdate(claim: OpsClaimDetail, form: ReviewForm): ClaimUpdateRequest {
  const payload: ClaimUpdateRequest = {}

  if (form.status !== claim.status) {
    payload.status = form.status
  }

  const ownerChanged = form.owner !== (claim.next_action.owner ?? NO_ACTION)
  const typeChanged = form.actionType !== (claim.next_action.type ?? NO_ACTION)
  const textChanged = form.actionText.trim() !== (claim.next_action.text ?? "").trim()

  if (form.owner === NO_ACTION) {
    if (ownerChanged || typeChanged || textChanged) {
      payload.next_action_owner = null
      payload.next_action_type = null
      payload.next_action_text = null
    }
  } else if (ownerChanged || typeChanged || textChanged) {
    payload.next_action_owner = form.owner as NextActionOwner
    if (typeChanged) {
      payload.next_action_type = form.actionType === NO_ACTION ? null : form.actionType
    }
    if (textChanged) {
      payload.next_action_text = form.actionText.trim() || null
    }
  }

  const publicMessage = form.publicMessage.trim()
  if (publicMessage) {
    payload.public_message = publicMessage
  }

  const internalNote = form.internalNote.trim()
  if (internalNote) {
    payload.internal_note = internalNote
  }

  return payload
}
