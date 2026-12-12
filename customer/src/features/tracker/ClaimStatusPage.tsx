import { Link, useParams } from "react-router-dom"
import { ArrowLeft, ArrowRight, RefreshCw, ShieldCheck } from "lucide-react"

import { api } from "@/shared/api/client"
import { Button } from "@/shared/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/ui/card"
import { formatDate, formatDateTime } from "@/shared/lib/format"
import { useAsyncData } from "@/shared/lib/use-async-data"
import { ClaimTypeIcon } from "@/shared/components/ClaimTypeIcon"
import { ErrorPanel } from "@/shared/components/ErrorPanel"
import { PageLoading } from "@/shared/components/PageLoading"
import { StatusBadge } from "@/shared/components/StatusBadge"
import { Timeline } from "@/features/tracker/Timeline"

export function ClaimStatusPage() {
  const { claimId = "" } = useParams()
  const claim = useAsyncData(() => api.getClaimStatus(claimId), [claimId], {
    refreshOnFocus: false,
  })

  if (claim.loading) return <PageLoading rows={3} />

  if (claim.error) {
    return (
      <div className="mx-auto max-w-2xl space-y-5">
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 text-sm text-muted-foreground underline-offset-4 hover:text-foreground hover:underline"
        >
          <ArrowLeft aria-hidden="true" className="size-4" />
          ClaimDesk home
        </Link>
        <ErrorPanel
          title="Claim not found"
          message={`We could not find ${claimId}. Check the reference on your filing confirmation.`}
          onRetry={claim.reload}
        />
        <p className="text-sm text-muted-foreground">
          If you filed with this policy,{" "}
          <Link to="/" className="font-medium text-foreground underline underline-offset-4">
            verify the policy number and registration
          </Link>{" "}
          to open the full claim.
        </p>
      </div>
    )
  }

  if (!claim.data) return null

  const detail = claim.data

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <Link
        to="/"
        className="inline-flex items-center gap-1.5 text-sm text-muted-foreground underline-offset-4 hover:text-foreground hover:underline"
      >
        <ArrowLeft aria-hidden="true" className="size-4" />
        ClaimDesk home
      </Link>

      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="space-y-2">
          <p className="text-xs font-medium tracking-[0.12em] text-muted-foreground uppercase">
            Claim status
          </p>
          <div className="flex items-center gap-3">
            <span className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-accent text-accent-foreground">
              <ClaimTypeIcon claimType={detail.claim_type} className="size-5" />
            </span>
            <div>
              <h1 className="text-2xl font-semibold tracking-[-0.02em]">{detail.claim_id}</h1>
              <p className="text-sm text-muted-foreground">
                {detail.claim_type_label} · filed {formatDate(detail.created_at)}
              </p>
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <StatusBadge status={detail.status} label={detail.status_label} />
          <Button variant="ghost" size="icon-sm" onClick={claim.reload} aria-label="Refresh status">
            <RefreshCw aria-hidden="true" />
          </Button>
        </div>
      </div>

      <Card>
        <CardContent className="space-y-2 pt-5">
          <p className="text-xs font-medium tracking-[0.08em] text-muted-foreground uppercase">
            {detail.next_action.owner === "customer"
              ? "Needs you"
              : detail.next_action.owner === "ops"
                ? "With claims team"
                : "No open action"}
          </p>
          <p className="text-lg leading-snug font-medium text-foreground">
            {detail.next_action.text ?? "No further action is needed from you right now."}
          </p>
          <p className="text-xs text-muted-foreground tabular-nums">
            Status updated {formatDateTime(detail.status_updated_at)}
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Public timeline</CardTitle>
          <CardDescription>
            Only messages meant for you are shown here. Internal claim notes stay with the claims
            team.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Timeline events={detail.timeline} />
        </CardContent>
      </Card>

      <Card className="border-primary/20 bg-accent/40">
        <CardContent className="space-y-3 pt-5">
          <div className="flex items-start gap-2.5">
            <ShieldCheck aria-hidden="true" className="mt-0.5 size-4.5 shrink-0 text-primary" />
            <div className="space-y-1">
              <p className="text-sm font-medium text-foreground">Need the full claim?</p>
              <p className="text-sm leading-relaxed text-muted-foreground">
                Verify the policy number and vehicle registration to see the policy details, add
                photos or documents and read every update.
              </p>
            </div>
          </div>
          <Button asChild size="sm">
            <Link to="/">
              Verify the policy
              <ArrowRight aria-hidden="true" />
            </Link>
          </Button>
        </CardContent>
      </Card>
    </div>
  )
}
