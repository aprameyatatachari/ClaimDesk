import { useNavigate, useParams } from "react-router-dom"
import {
  ArrowLeft,
  CalendarDays,
  Camera,
  CheckCircle2,
  Circle,
  CircleAlert,
  FileText,
  MapPin,
  RotateCw,
  ShieldCheck,
  Wrench,
} from "lucide-react"

import { api } from "@/shared/api/client"
import type { OpsClaimDetail } from "@/shared/api/types"
import { Badge } from "@/shared/ui/badge"
import { Button } from "@/shared/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/ui/card"
import { Separator } from "@/shared/ui/separator"
import { cn } from "@/shared/lib/utils"
import {
  formatDate,
  formatDateTime,
  formatFileSize,
  formatInr,
} from "@/shared/lib/format"
import { useAsyncData } from "@/shared/lib/use-async-data"
import { ErrorPanel } from "@/shared/components/ErrorPanel"
import { PageLoading } from "@/shared/components/PageLoading"
import { StatusBadge } from "@/shared/components/StatusBadge"
import { OpsTimeline } from "@/features/review/OpsTimeline"
import { ReviewPanel } from "@/features/review/ReviewPanel"
import { AutomationCard } from "@/features/review/AutomationCard"

export function OpsClaimDetailPage() {
  const { claimId = "" } = useParams()
  const navigate = useNavigate()
  const claim = useAsyncData(() => api.getClaim(claimId), [claimId], { refreshOnFocus: false })
  const config = useAsyncData(() => api.getConfig(), [])

  if (!claim.data && claim.loading) return <PageLoading rows={4} />

  if (claim.error) {
    return (
      <ErrorPanel
        title="Could not load this claim"
        message={claim.error.message}
        onRetry={claim.reload}
      />
    )
  }

  if (!claim.data) return null

  const detail = claim.data
  const isTheft = detail.claim_type === "theft"

  return (
    <div className="space-y-5">
      <div className="space-y-3">
        <button
          type="button"
          onClick={() => navigate("/")}
          className="inline-flex items-center gap-1.5 text-sm text-muted-foreground underline-offset-4 hover:text-foreground hover:underline"
        >
          <ArrowLeft aria-hidden="true" className="size-4" />
          Claims queue
        </button>

        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-2xl font-semibold tracking-[-0.02em]">{detail.claim_id}</h1>
              <StatusBadge status={detail.status} label={detail.status_label} />
            </div>
            <p className="text-sm text-muted-foreground">
              {detail.claim_type_label} · {detail.policy.holder_first_name} ·{" "}
              {detail.policy.make_model} ({detail.policy.reg_no})
            </p>
            <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
              <span className="flex items-center gap-1">
                <CalendarDays aria-hidden="true" className="size-3.5" />
                Incident {formatDate(detail.incident_date)}
              </span>
              <span>Submitted {formatDateTime(detail.reported_at)}</span>
              <span>Status changed {formatDateTime(detail.status_updated_at)}</span>
            </p>
          </div>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={claim.reload}
            disabled={claim.loading}
            className="w-fit"
          >
            <RotateCw aria-hidden="true" className={claim.loading ? "animate-spin" : undefined} />
            Refresh
          </Button>
        </div>
      </div>

      <CurrentAction detail={detail} />

      <AutomationCard detail={detail} />

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_22rem] xl:items-start">
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Claim details</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-sm leading-relaxed text-foreground">{detail.description}</p>
              <Separator />
              <div className="grid gap-2.5 sm:grid-cols-2">
                <Declaration
                  label="Valid driving licence"
                  value={detail.declarations.driver_had_valid_licence ? "Yes" : "No"}
                  tone={detail.declarations.driver_had_valid_licence ? "ok" : "bad"}
                />
                <Declaration
                  label="Alcohol involved"
                  value={detail.declarations.alcohol_involved ? "Yes" : "No"}
                  tone={detail.declarations.alcohol_involved ? "bad" : "ok"}
                />
                <Declaration
                  label="Commercial use"
                  value={detail.declarations.commercial_use ? "Yes" : "No"}
                  tone={detail.declarations.commercial_use ? "warn" : "ok"}
                />
                <Declaration
                  label="Reported cause"
                  value={
                    typeof detail.declarations.cause === "string" && detail.declarations.cause
                      ? detail.declarations.cause
                      : "Not recorded"
                  }
                  tone="neutral"
                />
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Documents</CardTitle>
              <CardDescription>Required for this claim type, and what has arrived.</CardDescription>
            </CardHeader>
            <CardContent>
              <ul className="divide-y divide-border">
                {detail.documents.map((document) => (
                  <li
                    key={document.document_type}
                    className="flex items-center gap-3 py-2.5 first:pt-0 last:pb-0"
                  >
                    {document.submitted ? (
                      <CheckCircle2 aria-hidden="true" className="size-4.5 shrink-0 text-success" />
                    ) : (
                      <Circle aria-hidden="true" className="size-4.5 shrink-0 text-muted-foreground/60" />
                    )}
                    <span className="flex-1 text-sm text-foreground">{document.label}</span>
                    <span className="text-xs text-muted-foreground">
                      {document.source === "derived" ? "derived" : document.source || "—"}
                    </span>
                    {document.required ? (
                      <Badge
                        variant="outline"
                        className="h-5 rounded-full border-border bg-muted px-1.5 text-[0.66rem] text-muted-foreground"
                      >
                        Required
                      </Badge>
                    ) : null}
                    <span
                      className={cn(
                        "w-16 text-right text-xs font-medium",
                        document.submitted ? "text-success" : "text-muted-foreground",
                      )}
                    >
                      {document.submitted ? "Received" : "Missing"}
                    </span>
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>{isTheft ? "Vehicle value estimate" : "Garage repair estimate"}</CardTitle>
              <CardDescription>
                {isTheft
                  ? "Insured value assessment for a stolen vehicle, not the approved amount."
                  : "Gross garage estimate is the sum of the lines, not the approved amount."}
              </CardDescription>
            </CardHeader>
            <CardContent>
              {detail.estimate_lines.length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-border text-left text-xs text-muted-foreground">
                        <th scope="col" className="pb-2 pr-3 font-medium">Item</th>
                        <th scope="col" className="pb-2 pr-3 font-medium">Part</th>
                        <th scope="col" className="pb-2 text-right font-medium">Amount</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border">
                      {detail.estimate_lines.map((line, index) => (
                        <tr key={`${line.item}-${index}`}>
                          <td className="py-2.5 pr-3 text-foreground">{line.item}</td>
                          <td className="py-2.5 pr-3 text-muted-foreground">{line.part_type_label}</td>
                          <td className="py-2.5 text-right text-foreground tabular-nums">
                            {formatInr(line.amount_inr)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                    <tfoot>
                      <tr className="border-t border-border">
                        <th scope="row" colSpan={2} className="pt-3 pr-3 text-left text-sm font-medium">
                          Gross estimate
                        </th>
                        <td className="pt-3 text-right text-sm font-semibold tabular-nums">
                          {formatInr(detail.garage_repair_estimate_inr)}
                        </td>
                      </tr>
                      {detail.approved_amount_inr !== null ? (
                        <tr>
                          <th scope="row" colSpan={2} className="pt-2 pr-3 text-left text-sm font-medium text-success">
                            Approved amount
                          </th>
                          <td className="pt-2 text-right text-sm font-semibold text-success tabular-nums">
                            {formatInr(detail.approved_amount_inr)}
                          </td>
                        </tr>
                      ) : null}
                    </tfoot>
                  </table>
                </div>
              ) : (
                <p className="text-sm text-muted-foreground">No estimate recorded.</p>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Camera aria-hidden="true" className="size-4 text-muted-foreground" />
                Photos
                <Badge variant="outline" className="h-5 px-1.5 text-[0.68rem] text-muted-foreground">
                  {detail.photos.length}
                </Badge>
              </CardTitle>
              <CardDescription>Stored damage photos supplied by the customer.</CardDescription>
            </CardHeader>
            <CardContent>
              {detail.photos.length > 0 ? (
                <ul className="grid grid-cols-2 gap-2.5 sm:grid-cols-3">
                  {detail.photos.map((photo) => (
                    <li key={photo.photo_id}>
                      <a
                        href={photo.url}
                        target="_blank"
                        rel="noreferrer"
                        className="group block overflow-hidden rounded-lg border border-border bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
                      >
                        <img
                          src={photo.url}
                          alt={photo.filename}
                          loading="lazy"
                          className="aspect-4/3 w-full object-cover transition-transform duration-200 group-hover:scale-[1.02]"
                        />
                        <span className="flex items-center justify-between gap-2 px-2 py-1.5">
                          <span className="truncate text-[0.7rem] text-muted-foreground">
                            {photo.filename}
                          </span>
                          <span className="shrink-0 text-[0.68rem] text-muted-foreground tabular-nums">
                            {formatFileSize(photo.size_bytes)}
                          </span>
                        </span>
                      </a>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-muted-foreground">No photos uploaded yet.</p>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileText aria-hidden="true" className="size-4 text-muted-foreground" />
                Audit trail
              </CardTitle>
              <CardDescription>
                Customer-visible events and internal notes, newest first.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <OpsTimeline events={detail.timeline} />
            </CardContent>
          </Card>
        </div>

        <aside className="space-y-4 xl:sticky xl:top-20">
          {config.data ? (
            <ReviewPanel
              key={detail.claim_id}
              claim={detail}
              nextActionTypes={config.data.next_action_types}
              onSaved={claim.reload}
            />
          ) : null}

          <Card size="sm">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-sm">
                <ShieldCheck aria-hidden="true" className="size-4 text-primary" />
                Policy and garage
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <dl className="space-y-2 text-sm">
                <MetaRow label="Policy" value={detail.policy.policy_no} />
                <MetaRow label="Holder" value={detail.policy.holder_first_name} />
                <MetaRow label="City" value={detail.policy.city} />
                <MetaRow label="Vehicle" value={detail.policy.make_model} />
                <MetaRow label="Registration" value={detail.policy.reg_no} />
                <MetaRow label="IDV" value={formatInr(detail.policy.idv_inr)} />
                <MetaRow
                  label="Zero dep"
                  value={detail.policy.zero_dep_addon ? "Included" : "Not included"}
                />
              </dl>
              <Separator />
              <div className="space-y-1">
                <p className="text-xs text-muted-foreground">Garage</p>
                <p className="flex items-center gap-1.5 text-sm font-medium text-foreground">
                  <Wrench aria-hidden="true" className="size-3.5 text-muted-foreground" />
                  {detail.garage?.name ?? "No garage"}
                </p>
                <p className="flex items-center gap-1.5 text-xs text-muted-foreground">
                  <MapPin aria-hidden="true" className="size-3.5" />
                  {detail.garage
                    ? `${detail.garage.city} · ${detail.garage.network ? "Cashless network" : "Reimbursement"}`
                    : "Vehicle reported stolen"}
                </p>
              </div>
            </CardContent>
          </Card>
        </aside>
      </div>
    </div>
  )
}

function CurrentAction({ detail }: { detail: OpsClaimDetail }) {
  const active = Boolean(detail.next_action.owner || detail.next_action.text)
  return (
    <div
      className={cn(
        "rounded-xl border px-4 py-3",
        active ? "border-warning/30 bg-warning-soft/60" : "border-border bg-card",
      )}
    >
      <div className="flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-2.5">
          <span className="mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-full bg-warning/15 text-warning">
            {active ? (
              <CircleAlert aria-hidden="true" className="size-4" />
            ) : (
              <CheckCircle2 aria-hidden="true" className="size-4" />
            )}
          </span>
          <div>
            <p className="text-[0.66rem] font-medium tracking-[0.08em] text-muted-foreground uppercase">
              Current next step · {detail.next_action.owner ?? "none"}
            </p>
            <p className="text-sm font-medium text-foreground">
              {detail.next_action.text ?? "No open action on this claim."}
            </p>
          </div>
        </div>
        {detail.next_action.type ? (
          <Badge variant="outline" className="h-5 w-fit px-1.5 text-[0.68rem] text-muted-foreground">
            {detail.next_action.type}
          </Badge>
        ) : null}
      </div>
    </div>
  )
}

function Declaration({
  label,
  value,
  tone,
}: {
  label: string
  value: string
  tone: "ok" | "bad" | "warn" | "neutral"
}) {
  const toneClass =
    tone === "ok"
      ? "border-success/25 bg-success-soft text-success"
      : tone === "bad"
        ? "border-destructive/25 bg-destructive/10 text-destructive"
        : tone === "warn"
          ? "border-warning/25 bg-warning-soft text-warning"
          : "border-border bg-muted text-muted-foreground"

  return (
    <div className="flex items-center justify-between gap-3 rounded-lg border border-border bg-card px-3 py-2">
      <span className="text-xs text-muted-foreground">{label}</span>
      <span
        className={cn(
          "rounded-full border px-2 py-0.5 text-[0.7rem] font-medium capitalize",
          toneClass,
        )}
      >
        {value}
      </span>
    </div>
  )
}

function MetaRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-start justify-between gap-3">
      <dt className="shrink-0 text-xs text-muted-foreground">{label}</dt>
      <dd className="text-right text-sm leading-snug text-foreground">{value}</dd>
    </div>
  )
}

