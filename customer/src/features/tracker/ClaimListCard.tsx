import { Link } from "react-router-dom"
import { ArrowUpRight, CalendarDays, CarFront, Wrench } from "lucide-react"

import type { ClaimSummary } from "@/shared/api/types"
import { StatusBadge } from "@/shared/components/StatusBadge"
import { ClaimTypeIcon } from "@/shared/components/ClaimTypeIcon"
import { formatDate, formatInr } from "@/shared/lib/format"

export function ClaimListCard({ claim }: { claim: ClaimSummary }) {
  return (
    <Link
      to={`/claims/${claim.claim_id}`}
      className="group block rounded-xl border border-border bg-card p-4 shadow-xs transition-colors hover:border-primary/35 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring sm:p-5"
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-start gap-3">
          <span className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-accent text-accent-foreground">
            <ClaimTypeIcon claimType={claim.claim_type} className="size-5" />
          </span>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <p className="font-medium tracking-tight text-foreground">{claim.claim_type_label}</p>
              <span className="text-xs text-muted-foreground">{claim.claim_id}</span>
            </div>
            <p className="mt-1 flex items-center gap-1.5 text-sm text-muted-foreground">
              <CalendarDays aria-hidden="true" className="size-3.5" />
              Incident on {formatDate(claim.incident_date)}
            </p>
          </div>
        </div>
        <StatusBadge status={claim.status} label={claim.status_label} />
      </div>

      <div className="mt-4 grid gap-2 border-t border-border pt-3 text-sm text-muted-foreground sm:grid-cols-3">
        <span className="flex items-center gap-1.5">
          <Wrench aria-hidden="true" className="size-3.5 shrink-0" />
          <span className="truncate">{claim.garage?.name ?? "No garage"}</span>
        </span>
        <span className="flex items-center gap-1.5">
          <CarFront aria-hidden="true" className="size-3.5 shrink-0" />
          <span className="truncate">
            {claim.garage?.city ?? "Vehicle reported stolen"}
          </span>
        </span>
        <span className="sm:text-right">{formatInr(claim.garage_repair_estimate_inr)} estimate</span>
      </div>

      {claim.next_action.text ? (
        <div className="mt-3 flex items-start justify-between gap-4 rounded-lg bg-muted/70 px-3 py-2.5">
          <div>
            <p className="text-[0.7rem] font-medium tracking-[0.08em] text-muted-foreground uppercase">
              {claim.next_action.owner === "customer" ? "Needs you" : "With claims team"}
            </p>
            <p className="mt-0.5 text-sm text-foreground">{claim.next_action.text}</p>
          </div>
          <ArrowUpRight
            aria-hidden="true"
            className="mt-0.5 size-4 shrink-0 text-muted-foreground transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5"
          />
        </div>
      ) : null}
    </Link>
  )
}
