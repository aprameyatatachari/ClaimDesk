import { describe, expect, it } from "vitest"

import type { ClaimStatus, NextAction, OpsClaimDetail } from "@/shared/api/types"
import {
  buildClaimUpdate,
  NO_ACTION,
  REJECTION_PUBLIC_MESSAGE,
  rejectionForm,
  type ReviewForm,
} from "@/features/review/update-payload"

function claimFixture(
  status: ClaimStatus = "MANUAL_REVIEW",
  nextAction: NextAction = { owner: "ops", type: "review_claim", text: "Check the photos." },
): OpsClaimDetail {
  return {
    claim_id: "CL-0201",
    policy: {
      policy_no: "MP-1001",
      holder_first_name: "Arjun",
      city: "Bengaluru",
      make_model: "Hyundai i20",
      reg_no: "KA-01-AB-1234",
      first_registration_date: "2022-08-09",
      idv_inr: 650000,
      start_date: "2025-08-10",
      end_date: "2027-08-09",
      zero_dep_addon: true,
      ncb_percent: 20,
    },
    garage: { garage_id: "GAR-001", name: "Silk Board Motors", city: "Bengaluru", network: true },
    claim_type: "accident",
    claim_type_label: "Accident",
    incident_date: "2026-12-01",
    reported_at: "2026-12-01T10:00:00",
    description: "Rear bumper dented.",
    status,
    status_label: "In review",
    status_updated_at: "2026-12-01T10:00:00",
    next_action: nextAction,
    declarations: {
      driver_had_valid_licence: true,
      alcohol_involved: false,
      commercial_use: false,
      cause: null,
    },
    documents: [],
    missing_documents: [],
    estimate_lines: [],
    garage_repair_estimate_inr: 14500,
    approved_amount_inr: null,
    estimated_payable_inr: null,
    ncb_at_stake_inr: null,
    decision_rule: null,
    decision_reason: null,
    flags: [],
    notifications: [],
    photos: [],
    timeline: [],
    created_at: "2026-12-01T10:00:00",
    updated_at: "2026-12-01T10:00:00",
  }
}

function formFixture(claim: OpsClaimDetail, overrides: Partial<ReviewForm> = {}): ReviewForm {
  return {
    status: claim.status,
    owner: claim.next_action.owner ?? NO_ACTION,
    actionType: claim.next_action.type ?? NO_ACTION,
    actionText: claim.next_action.text ?? "",
    publicMessage: "",
    internalNote: "",
    ...overrides,
  }
}

describe("buildClaimUpdate", () => {
  it("returns an empty payload when nothing changed", () => {
    const claim = claimFixture()
    expect(buildClaimUpdate(claim, formFixture(claim))).toEqual({})
  })

  it("sends only the status when only the status changed", () => {
    const claim = claimFixture()
    const payload = buildClaimUpdate(claim, formFixture(claim, { status: "DOCS_PENDING" }))
    expect(payload).toEqual({ status: "DOCS_PENDING" })
  })

  it("sends trimmed public messages and internal notes", () => {
    const claim = claimFixture()
    const payload = buildClaimUpdate(
      claim,
      formFixture(claim, {
        publicMessage: "  We need the RC.  ",
        internalNote: "  Called the customer.  ",
      }),
    )
    expect(payload).toEqual({
      public_message: "We need the RC.",
      internal_note: "Called the customer.",
    })
  })

  it("ignores whitespace-only messages", () => {
    const claim = claimFixture()
    expect(
      buildClaimUpdate(claim, formFixture(claim, { publicMessage: "   ", internalNote: "\n" })),
    ).toEqual({})
  })

  it("clears the whole next action when the owner becomes none", () => {
    const claim = claimFixture()
    const payload = buildClaimUpdate(claim, formFixture(claim, { owner: NO_ACTION }))
    expect(payload).toEqual({
      next_action_owner: null,
      next_action_type: null,
      next_action_text: null,
    })
  })

  it("hands the next action to the customer with new wording", () => {
    const claim = claimFixture()
    const payload = buildClaimUpdate(
      claim,
      formFixture(claim, {
        owner: "customer",
        actionType: "upload_photos",
        actionText: "  Add a photo of the boot lid.  ",
      }),
    )
    expect(payload).toEqual({
      next_action_owner: "customer",
      next_action_type: "upload_photos",
      next_action_text: "Add a photo of the boot lid.",
    })
  })

  it("sends a null action text when the wording is cleared", () => {
    const claim = claimFixture()
    const payload = buildClaimUpdate(claim, formFixture(claim, { actionText: "" }))
    expect(payload).toEqual({ next_action_owner: "ops", next_action_text: null })
  })

  it("sends a null action type when the type returns to the sentinel", () => {
    const claim = claimFixture()
    const payload = buildClaimUpdate(claim, formFixture(claim, { actionType: NO_ACTION }))
    expect(payload).toEqual({ next_action_owner: "ops", next_action_type: null })
  })

  it("treats an existing no-next-action claim as unchanged", () => {
    const claim = claimFixture("APPROVED", { owner: null, type: null, text: null })
    expect(buildClaimUpdate(claim, formFixture(claim))).toEqual({})
  })

  it("builds a complete rejection payload from the preset", () => {
    const claim = claimFixture("REJECT_RECOMMENDED", {
      owner: "ops",
      type: "review_claim",
      text: "Confirm the rejection recommendation.",
    })
    const payload = buildClaimUpdate(claim, rejectionForm())

    expect(payload.status).toBe("REJECTED")
    expect(payload.next_action_owner).toBeNull()
    expect(payload.next_action_type).toBeNull()
    expect(payload.next_action_text).toBeNull()
    expect(payload.public_message).toBe(REJECTION_PUBLIC_MESSAGE)
    expect(payload.internal_note).toBeUndefined()
  })
})
