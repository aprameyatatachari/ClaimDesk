import { Link } from "react-router-dom"
import { FilePlus2, ShieldCheck, RotateCw } from "lucide-react"

import { api } from "@/shared/api/client"
import { Button } from "@/shared/ui/button"
import { EmptyState } from "@/shared/components/EmptyState"
import { ErrorPanel } from "@/shared/components/ErrorPanel"
import { PageLoading } from "@/shared/components/PageLoading"
import { useAsyncData } from "@/shared/lib/use-async-data"
import { formatDate } from "@/shared/lib/format"
import { useSession } from "@/features/session/use-session"
import { ClaimListCard } from "@/features/tracker/ClaimListCard"

export function ClaimsListPage() {
  const { policy } = useSession()
  const claims = useAsyncData(() => api.getClaims(), [])

  if (!policy) return null

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="space-y-2">
          <h1 className="text-2xl font-semibold tracking-[-0.02em]">Your claims</h1>
          <p className="text-sm text-muted-foreground">
            {policy.make_model} · {policy.reg_no} · policy {policy.policy_no}
          </p>
        </div>
        <Link to="/claims/new">
          <Button type="button" size="lg" className="h-9">
            <FilePlus2 aria-hidden="true" />
            File a claim
          </Button>
        </Link>
      </div>

      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 rounded-lg border border-border bg-card px-4 py-3 text-sm text-muted-foreground">
        <span className="flex items-center gap-1.5 text-foreground">
          <ShieldCheck aria-hidden="true" className="size-4 text-primary" />
          Policy verified
        </span>
        <span>Cover until {formatDate(policy.end_date)}</span>
        <span className="hidden sm:inline">·</span>
        <span>{policy.holder_first_name}</span>
      </div>

      {claims.loading ? <PageLoading rows={2} /> : null}

      {claims.error ? (
        <ErrorPanel
          title="Could not load your claims"
          message={claims.error.message}
          onRetry={claims.reload}
        />
      ) : null}

      {!claims.loading && !claims.error && claims.data ? (
        claims.data.length > 0 ? (
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <p className="text-sm text-muted-foreground">
                {claims.data.length} {claims.data.length === 1 ? "claim" : "claims"}
              </p>
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={claims.reload}
                className="text-muted-foreground"
              >
                <RotateCw aria-hidden="true" />
                Refresh
              </Button>
            </div>
            {claims.data.map((claim) => (
              <ClaimListCard key={claim.claim_id} claim={claim} />
            ))}
          </div>
        ) : (
          <EmptyState
            icon={<FilePlus2 className="size-5" />}
            title="No claims on this policy yet"
            description="When something happens to the car, file a claim here. You can add photos now or come back to the tracker later."
            action={
              <Link to="/claims/new">
                <Button type="button" className="mt-1">
                  File your first claim
                </Button>
              </Link>
            }
          />
        )
      ) : null}
    </div>
  )
}
