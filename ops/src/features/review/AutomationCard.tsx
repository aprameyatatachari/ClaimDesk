import { Bot, CircleAlert, Mail } from "lucide-react"

import type { OpsClaimDetail } from "@/shared/api/types"
import { Badge } from "@/shared/ui/badge"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/ui/card"
import { formatInr } from "@/shared/lib/format"

export function AutomationCard({ detail }: { detail: OpsClaimDetail }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Bot aria-hidden="true" className="size-4 text-muted-foreground" />
          Engine decision
          {detail.decision_rule ? (
            <Badge variant="secondary" className="font-mono text-[0.68rem]">
              {detail.decision_rule}
            </Badge>
          ) : null}
        </CardTitle>
        <CardDescription>What the rules engine decided when the claim was filed.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {detail.decision_rule === null ? (
          <p className="text-sm leading-relaxed text-muted-foreground">
            No engine decision. This claim was filed before automation, so a reviewer set its
            status by hand.
          </p>
        ) : (
          <>
            <p className="text-sm leading-relaxed text-foreground">{detail.decision_reason}</p>
            <dl className="flex flex-wrap gap-x-8 gap-y-2">
              <div>
                <dt className="text-xs text-muted-foreground">Estimated payout</dt>
                <dd className="text-sm font-semibold text-foreground tabular-nums">
                  {detail.estimated_payable_inr === null
                    ? "—"
                    : formatInr(detail.estimated_payable_inr)}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-muted-foreground">NCB at stake</dt>
                <dd className="text-sm font-semibold text-foreground tabular-nums">
                  {detail.ncb_at_stake_inr === null ? "—" : formatInr(detail.ncb_at_stake_inr)}
                </dd>
              </div>
            </dl>
          </>
        )}

        {detail.flags.length > 0 ? (
          <ul className="space-y-1.5">
            {detail.flags.map((flag) => (
              <li key={flag.flag} className="flex items-start gap-2 text-sm">
                <CircleAlert aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-warning" />
                <p className="leading-relaxed text-foreground">
                  <span className="font-medium">{flagLabel(flag.flag)}</span> · {flag.reason}
                </p>
              </li>
            ))}
          </ul>
        ) : null}

        {detail.notifications.length > 0 ? (
          <div className="flex flex-wrap items-center gap-1.5">
            <Mail aria-hidden="true" className="size-4 text-muted-foreground" />
            {detail.notifications.map((notification) => (
              <Badge
                key={`${notification.template}-${notification.created_at}`}
                variant="outline"
                className="text-[0.68rem] text-muted-foreground"
              >
                {notification.template} → {notification.recipient}
              </Badge>
            ))}
          </div>
        ) : null}
      </CardContent>
    </Card>
  )
}

const FLAG_LABELS: Record<string, string> = {
  EARLY_CLAIM: "Early claim",
  LATE_INTIMATION: "Late intimation",
  DUPLICATE_SUSPECTED: "Duplicate suspected",
  TOTAL_LOSS_CANDIDATE: "Total loss candidate",
  HIGH_VALUE: "High value",
  ZERO_DEP_EXHAUSTED: "Zero-dep exhausted",
  NCB_ADVISORY: "NCB advisory",
  POLICY_INACTIVE: "Policy inactive",
  EXCLUSION: "Exclusion",
}

function flagLabel(flag: string): string {
  return FLAG_LABELS[flag] ?? flag.replaceAll("_", " ").toLowerCase()
}
