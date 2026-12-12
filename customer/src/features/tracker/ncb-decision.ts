import { formatInr } from "@/shared/lib/format"

/** The customer's answer to the no-claim-bonus advisory, one-shot. */
export type NcbDecision = "proceed" | "withdraw"

/**
 * Plain-language comparison shown to the customer. Returns null when the
 * numbers needed for the trade-off are missing.
 */
export function ncbComparisonText(
  estimatedPayableInr: number | null,
  ncbAtStakeInr: number | null,
): string | null {
  if (estimatedPayableInr === null || ncbAtStakeInr === null) return null
  if (ncbAtStakeInr <= 0) return null
  if (estimatedPayableInr <= 0) {
    return `This claim has no payable estimate, and claiming it would use up your no-claim bonus of ${formatInr(ncbAtStakeInr)} at renewal.`
  }
  if (ncbAtStakeInr > estimatedPayableInr) {
    return `We estimate this claim pays ${formatInr(estimatedPayableInr)}. Claiming it uses up your no-claim bonus, worth ${formatInr(ncbAtStakeInr)} at renewal — more than the payout itself. You can still claim it if you prefer.`
  }
  return `We estimate this claim pays ${formatInr(estimatedPayableInr)}. Claiming it uses up your no-claim bonus, worth ${formatInr(ncbAtStakeInr)} at renewal.`
}
