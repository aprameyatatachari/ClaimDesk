import { describe, expect, it } from "vitest"

import { ncbComparisonText } from "./ncb-decision"

describe("ncbComparisonText", () => {
  it("flags when the payout is smaller than the bonus at stake", () => {
    const text = ncbComparisonText(2500, 2800)
    expect(text).toContain("₹2,500")
    expect(text).toContain("₹2,800")
    expect(text).toContain("more than the payout")
  })

  it("stays neutral when the payout is the larger number", () => {
    const text = ncbComparisonText(9000, 2000)
    expect(text).toContain("₹9,000")
    expect(text).toContain("₹2,000")
    expect(text).not.toContain("more than the payout")
  })

  it("returns null when either figure is missing", () => {
    expect(ncbComparisonText(null, 2800)).toBeNull()
    expect(ncbComparisonText(2500, null)).toBeNull()
  })

  it("returns null when no bonus is at stake", () => {
    expect(ncbComparisonText(2500, 0)).toBeNull()
  })
})
