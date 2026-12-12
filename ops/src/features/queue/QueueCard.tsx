import { Link } from "react-router-dom"
import { ArrowUpRight, CalendarDays, Camera, Wrench } from "lucide-react"

import type { OpsQueueRow } from "@/shared/api/types"
import { StatusBadge } from "@/shared/components/StatusBadge"
import { formatDate, formatInr } from "@/shared/lib/format"

export function QueueCard({ row }: { row: OpsQueueRow }) {
  return (
    <Link
      to={`/claims/${encodeURIComponent(row.claim_id)}`}
      className="block rounded-xl border border-border bg-card p-4 shadow-xs transition-colors hover:border-primary/35 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="font-medium tracking-wide text-foreground">{row.claim_id}</p>
          <p className="mt-0.5 text-sm text-muted-foreground">
            {row.claim_type_label} · {row.holder_first_name}
          </p>
        </div>
        <StatusBadge status={row.status} label={row.status_label} />
      </div>

      <div className="mt-3 grid gap-1.5 text-xs text-muted-foreground">
        <p className="text-sm text-foreground">
          {row.make_model} <span className="text-muted-foreground">· {row.reg_no}</span>
        </p>
        <p className="flex items-center gap-1.5">
          <Wrench aria-hidden="true" className="size-3.5" />
          {row.garage_name ?? "No garage"}
        </p>
        <p className="flex items-center gap-1.5">
          <CalendarDays aria-hidden="true" className="size-3.5" />
          Submitted {formatDate(row.submitted_at)}
        </p>
        <p className="flex items-center gap-1.5">
          <Camera aria-hidden="true" className="size-3.5" />
          {row.photo_count} {row.photo_count === 1 ? "photo" : "photos"} ·{" "}
          {formatInr(row.garage_repair_estimate_inr)} estimate
        </p>
      </div>

      {row.next_action.text ? (
        <div className="mt-3 flex items-start justify-between gap-3 rounded-lg bg-muted/70 px-3 py-2">
          <div>
            <p className="text-[0.66rem] font-medium tracking-[0.08em] text-muted-foreground uppercase">
              {row.next_action.owner === "customer" ? "Waiting on customer" : "Needs ops"}
            </p>
            <p className="mt-0.5 text-sm leading-snug text-foreground">{row.next_action.text}</p>
          </div>
          <ArrowUpRight aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-muted-foreground" />
        </div>
      ) : null}
    </Link>
  )
}
