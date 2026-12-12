import { Link, useNavigate } from "react-router-dom"

import type { OpsQueueRow } from "@/shared/api/types"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/shared/ui/table"
import { StatusBadge } from "@/shared/components/StatusBadge"
import { formatDate, formatInr } from "@/shared/lib/format"

export function QueueTable({ rows }: { rows: OpsQueueRow[] }) {
  const navigate = useNavigate()

  return (
    <div className="overflow-hidden rounded-xl border border-border bg-card">
      <Table>
        <TableHeader>
          <TableRow className="bg-muted/40 hover:bg-muted/40">
            <TableHead className="pl-4">Claim</TableHead>
            <TableHead>Policyholder and vehicle</TableHead>
            <TableHead>Status</TableHead>
            <TableHead>Next step</TableHead>
            <TableHead className="text-right">Estimate</TableHead>
            <TableHead className="pr-4 text-right">Submitted</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {rows.map((row) => {
            const open = () => navigate(`/claims/${encodeURIComponent(row.claim_id)}`)
            return (
              <TableRow
                key={row.claim_id}
                onClick={open}
                onKeyDown={(event) => {
                  if (event.key === "Enter") open()
                }}
                tabIndex={0}
                className="cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-ring"
              >
                <TableCell className="py-3 pl-4 align-top">
                  <Link
                    to={`/claims/${encodeURIComponent(row.claim_id)}`}
                    onClick={(event) => event.stopPropagation()}
                    className="font-medium tracking-wide text-foreground underline-offset-4 hover:underline"
                  >
                    {row.claim_id}
                  </Link>
                  <p className="mt-0.5 text-xs text-muted-foreground">{row.claim_type_label}</p>
                </TableCell>
                <TableCell className="py-3 align-top">
                  <p className="text-sm font-medium text-foreground">
                    {row.holder_first_name} · {row.make_model}
                  </p>
                  <p className="mt-0.5 text-xs text-muted-foreground">
                    {row.policy_no} · {row.reg_no}
                  </p>
                </TableCell>
                <TableCell className="py-3 align-top">
                  <StatusBadge status={row.status} label={row.status_label} />
                </TableCell>
                <TableCell className="max-w-56 py-3 align-top whitespace-normal">
                  {row.next_action.text ? (
                    <>
                      <p className="text-xs font-medium tracking-[0.06em] text-muted-foreground uppercase">
                        {row.next_action.owner === "customer" ? "Customer" : "Ops"}
                      </p>
                      <p className="mt-0.5 line-clamp-2 text-sm leading-snug text-foreground">
                        {row.next_action.text}
                      </p>
                    </>
                  ) : (
                    <span className="text-xs text-muted-foreground">No open action</span>
                  )}
                </TableCell>
                <TableCell className="py-3 text-right align-top text-sm tabular-nums">
                  {formatInr(row.garage_repair_estimate_inr)}
                </TableCell>
                <TableCell className="py-3 pr-4 text-right align-top text-xs text-muted-foreground tabular-nums">
                  {formatDate(row.submitted_at)}
                </TableCell>
              </TableRow>
            )
          })}
        </TableBody>
      </Table>
    </div>
  )
}
