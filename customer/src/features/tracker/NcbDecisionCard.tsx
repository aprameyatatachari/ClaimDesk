import { useState } from "react"
import { CircleAlert, LoaderCircle, ShieldQuestion } from "lucide-react"

import { api, ApiError } from "@/shared/api/client"
import { Button } from "@/shared/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/shared/ui/dialog"

import { ncbComparisonText, type NcbDecision } from "./ncb-decision"

interface NcbDecisionCardProps {
  claimId: string
  estimatedPayableInr: number | null
  ncbAtStakeInr: number | null
  decided: NcbDecision | null
  onDecided: () => void
}

export function NcbDecisionCard({
  claimId,
  estimatedPayableInr,
  ncbAtStakeInr,
  decided,
  onDecided,
}: NcbDecisionCardProps) {
  const [confirming, setConfirming] = useState(false)
  const [saving, setSaving] = useState<NcbDecision | null>(null)
  const [error, setError] = useState<string | null>(null)
  const comparison = ncbComparisonText(estimatedPayableInr, ncbAtStakeInr)

  if (decided) {
    return (
      <div className="rounded-xl border border-border bg-muted/50 px-4 py-3.5 sm:px-5">
        <p className="text-sm font-medium text-foreground">
          {decided === "proceed"
            ? "You chose to continue this claim. It is now with the claims team."
            : "You closed this claim without claiming. Your no-claim bonus is unaffected."}
        </p>
      </div>
    )
  }

  async function decide(decision: NcbDecision) {
    setSaving(decision)
    setError(null)
    try {
      await api.recordDecision(claimId, decision)
      setConfirming(false)
      onDecided()
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? caught.message
          : "Your decision could not be saved. Check your connection and try again.",
      )
    } finally {
      setSaving(null)
    }
  }

  return (
    <div
      id="decision"
      className="scroll-mt-24 rounded-xl border border-primary/30 bg-accent/50 px-4 py-4 sm:px-5"
    >
      <div className="flex items-start gap-3">
        <span className="mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground">
          <ShieldQuestion aria-hidden="true" className="size-4" />
        </span>
        <div className="min-w-0 flex-1 space-y-3">
          <div className="space-y-1">
            <p className="text-xs font-medium tracking-[0.08em] text-primary uppercase">
              Your decision needed
            </p>
            <p className="text-sm leading-relaxed font-medium text-foreground">
              {comparison ?? "Tell us whether you want to continue with this claim."}
            </p>
          </div>

          {error ? (
            <p
              className="rounded-lg bg-destructive/10 px-3 py-2 text-xs leading-relaxed text-destructive"
              role="alert"
            >
              {error}
            </p>
          ) : null}

          <div className="flex flex-col gap-2 sm:flex-row">
            <Button
              type="button"
              size="sm"
              disabled={saving !== null}
              onClick={() => decide("proceed")}
            >
              {saving === "proceed" ? (
                <>
                  <LoaderCircle className="animate-spin" aria-hidden="true" />
                  Saving
                </>
              ) : (
                "Continue with claim"
              )}
            </Button>
            <Button
              type="button"
              size="sm"
              variant="outline"
              disabled={saving !== null}
              onClick={() => setConfirming(true)}
            >
              {saving === "withdraw" ? (
                <>
                  <LoaderCircle className="animate-spin" aria-hidden="true" />
                  Saving
                </>
              ) : (
                "Close without claiming"
              )}
            </Button>
          </div>
        </div>
      </div>

      <Dialog open={confirming} onOpenChange={setConfirming}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Close this claim without claiming?</DialogTitle>
            <DialogDescription>
              The claim closes with no payout. Your no-claim bonus stays intact and stays available
              at renewal. This cannot be undone.
            </DialogDescription>
          </DialogHeader>
          {error ? (
            <p className="flex items-start gap-2 rounded-lg bg-destructive/10 px-3 py-2 text-xs text-destructive" role="alert">
              <CircleAlert aria-hidden="true" className="mt-0.5 size-3.5 shrink-0" />
              {error}
            </p>
          ) : null}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setConfirming(false)}>
              Keep the claim
            </Button>
            <Button
              type="button"
              variant="destructive"
              disabled={saving !== null}
              onClick={() => decide("withdraw")}
            >
              {saving === "withdraw" ? (
                <>
                  <LoaderCircle className="animate-spin" aria-hidden="true" />
                  Closing
                </>
              ) : (
                "Close claim"
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
