import { describe, expect, it } from "vitest"

import {
  draftToPayload,
  emptyDraft,
  estimateTotalInr,
  newEstimateLine,
  showsRepairEstimate,
  validateDraft,
  type ClaimDraft,
} from "@/features/filing/claim-form"

const TODAY = "2026-12-12"

function completeDraft(overrides: Partial<ClaimDraft> = {}): ClaimDraft {
  return {
    ...emptyDraft(),
    incidentDate: "2026-12-01",
    description: "Rear bumper dented while parked outside the office.",
    garageId: "GAR-001",
    documents: ["RC", "REPAIR_ESTIMATE"],
    estimate: [{ ...newEstimateLine("metal"), item: "Rear bumper", amount: "14500" }],
    ...overrides,
  }
}

describe("validateDraft", () => {
  it("accepts a complete claim", () => {
    expect(validateDraft(completeDraft(), TODAY)).toEqual({})
  })

  it("requires an incident date", () => {
    expect(validateDraft(completeDraft({ incidentDate: "" }), TODAY).incidentDate).toMatch(
      /choose the date/i,
    )
  })

  it("rejects an incident date after the demo today", () => {
    expect(validateDraft(completeDraft({ incidentDate: "2026-12-13" }), TODAY).incidentDate).toMatch(
      /future/i,
    )
  })

  it("accepts the demo today as the incident date", () => {
    expect(validateDraft(completeDraft({ incidentDate: TODAY }), TODAY).incidentDate).toBeUndefined()
  })

  it("requires a description of at least 10 characters", () => {
    expect(validateDraft(completeDraft({ description: "   dent   " }), TODAY).description).toBeDefined()
    expect(
      validateDraft(completeDraft({ description: "Ten chars!!" }), TODAY).description,
    ).toBeUndefined()
  })

  it("requires a garage", () => {
    expect(validateDraft(completeDraft({ garageId: "" }), TODAY).garageId).toBeDefined()
  })

  it("accepts a theft claim with no garage or estimate", () => {
    const draft = completeDraft({
      claimType: "theft",
      garageId: "",
      estimate: [{ ...newEstimateLine(), item: "", amount: "5000" }],
    })
    expect(validateDraft(draft, TODAY)).toEqual({})
  })

  it("rejects an estimate line with only an amount or only an item", () => {
    const amountOnly = completeDraft({
      estimate: [{ ...newEstimateLine(), item: "", amount: "5000" }],
    })
    const itemOnly = completeDraft({
      estimate: [{ ...newEstimateLine(), item: "Bonnet", amount: "" }],
    })
    expect(validateDraft(amountOnly, TODAY).estimate).toBeDefined()
    expect(validateDraft(itemOnly, TODAY).estimate).toBeDefined()
  })

  it("accepts partial estimate lines when REPAIR_ESTIMATE is not ticked", () => {
    const amountOnly = completeDraft({
      documents: ["RC"],
      estimate: [{ ...newEstimateLine(), item: "", amount: "5000" }],
    })
    expect(validateDraft(amountOnly, TODAY)).toEqual({})
  })

  it("ignores a completely blank estimate line", () => {
    const draft = completeDraft()
    draft.estimate.push(newEstimateLine())
    expect(validateDraft(draft, TODAY).estimate).toBeUndefined()
  })
})

describe("showsRepairEstimate", () => {
  it("shows the estimate when REPAIR_ESTIMATE is ticked", () => {
    expect(showsRepairEstimate(completeDraft())).toBe(true)
  })

  it("hides the estimate when REPAIR_ESTIMATE is not ticked", () => {
    expect(showsRepairEstimate(completeDraft({ documents: ["RC"] }))).toBe(false)
  })

  it("hides the estimate for a theft claim", () => {
    expect(showsRepairEstimate(completeDraft({ claimType: "theft" }))).toBe(false)
  })
})

describe("estimateTotalInr", () => {
  it("adds valid lines and ignores blank or negative amounts", () => {
    const lines = [
      { ...newEstimateLine(), item: "Bumper", amount: "14500.4" },
      { ...newEstimateLine(), item: "Paint", amount: "3000" },
      { ...newEstimateLine(), item: "Blank", amount: "" },
      { ...newEstimateLine(), item: "Discount", amount: "-2000" },
    ]
    expect(estimateTotalInr(lines)).toBe(17500)
  })

  it("returns zero for a claim with no estimate lines", () => {
    expect(estimateTotalInr([])).toBe(0)
  })
})

describe("draftToPayload", () => {
  it("maps the draft onto the API shape", () => {
    const payload = draftToPayload(completeDraft())
    expect(payload).toMatchObject({
      garage_id: "GAR-001",
      claim_type: "accident",
      incident_date: "2026-12-01",
      description: "Rear bumper dented while parked outside the office.",
      declarations: {
        driver_had_valid_licence: true,
        alcohol_involved: false,
        commercial_use: false,
        cause: null,
      },
      documents_submitted: ["RC", "REPAIR_ESTIMATE"],
      estimate: [{ item: "Rear bumper", part_type: "metal", amount_inr: 14500 }],
    })
  })

  it("never sends PHOTOS as a declared document", () => {
    const payload = draftToPayload(completeDraft({ documents: ["RC", "PHOTOS"] }))
    expect(payload.documents_submitted).toEqual(["RC"])
  })

  it("drops blank estimate lines and rounds typed rupees", () => {
    const draft = completeDraft()
    draft.estimate = [
      { ...newEstimateLine(), item: "  Bumper  ", amount: " 14500.6 " },
      newEstimateLine(),
    ]
    expect(draftToPayload(draft).estimate).toEqual([
      { item: "Bumper", part_type: "metal", amount_inr: 14501 },
    ])
  })

  it("trims the description", () => {
    const payload = draftToPayload(completeDraft({ description: "  Dented boot lid.  " }))
    expect(payload.description).toBe("Dented boot lid.")
  })

  it("does not send an estimate when REPAIR_ESTIMATE is not ticked", () => {
    const payload = draftToPayload(completeDraft({ documents: ["RC"] }))
    expect(payload.estimate).toEqual([])
  })

  it("sends neither a garage nor an estimate for theft", () => {
    const payload = draftToPayload(
      completeDraft({ claimType: "theft", garageId: "GAR-001" }),
    )
    expect(payload.garage_id).toBeNull()
    expect(payload.estimate).toEqual([])
  })
})
