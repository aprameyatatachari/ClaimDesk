import { useEffect, useState } from "react"
import { Link, useLocation, useNavigate, useParams } from "react-router-dom"
import {
  ArrowLeft,
  CalendarDays,
  Camera,
  Check,
  CheckCircle2,
  Circle,
  CircleAlert,
  Clock,
  FileText,
  LoaderCircle,
  MapPin,
  RotateCw,
  ShieldCheck,
  Upload,
  Wrench,
  X,
} from "lucide-react"

import { api, ApiError } from "@/shared/api/client"
import type { Photo } from "@/shared/api/types"
import { Badge } from "@/shared/ui/badge"
import { Button } from "@/shared/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/ui/card"
import { Separator } from "@/shared/ui/separator"
import { cn } from "@/shared/lib/utils"
import { formatDate, formatDateTime, formatFileSize, formatInr } from "@/shared/lib/format"
import { useAsyncData } from "@/shared/lib/use-async-data"
import { ClaimTypeIcon } from "@/shared/components/ClaimTypeIcon"
import { ErrorPanel } from "@/shared/components/ErrorPanel"
import { PageLoading } from "@/shared/components/PageLoading"
import { StatusBadge } from "@/shared/components/StatusBadge"
import { useSession } from "@/features/session/use-session"
import { PhotoPicker } from "@/features/filing/PhotoPicker"
import {
  DocumentUploadSection,
  UPLOADABLE_DOCUMENT_TYPES,
} from "@/features/tracker/DocumentUploadSection"
import { NcbDecisionCard } from "@/features/tracker/NcbDecisionCard"
import { Timeline } from "@/features/tracker/Timeline"

interface FiledLocationState {
  justFiled?: boolean
  uploadWarning?: string | null
}

/** Closed states: no more uploads or decisions are possible. */
const TERMINAL_STATUSES = new Set([
  "APPROVED",
  "SETTLED",
  "REJECTED",
  "REJECT_RECOMMENDED",
  "AUTO_CLOSED",
])

export function ClaimDetailPage() {
  const { claimId = "" } = useParams()
  const location = useLocation()
  const navigate = useNavigate()
  const { refresh: refreshSession } = useSession()
  const claim = useAsyncData(() => api.getClaim(claimId), [claimId])
  const config = useAsyncData(() => api.getConfig(), [])
  const [banner, setBanner] = useState<FiledLocationState | null>(
    (location.state as FiledLocationState | null) ?? null,
  )

  useEffect(() => {
    if (claim.error instanceof ApiError && claim.error.status === 401) {
      void refreshSession()
    }
  }, [claim.error, refreshSession])

  useEffect(() => {
    if (location.state) {
      navigate(location.pathname, { replace: true, state: null })
    }
  }, [location.pathname, location.state, navigate])

  if (claim.loading) return <PageLoading rows={3} />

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
  const isTerminal = TERMINAL_STATUSES.has(detail.status)
  const actionTarget =
    detail.next_action.type === "upload_photos"
      ? "#photos"
      : detail.next_action.type === "provide_documents"
        ? "#documents"
        : detail.next_action.type === "confirm_ncb"
          ? "#decision"
          : null
  const showDecisionCard =
    detail.status === "CUSTOMER_CONFIRMATION_PENDING" || detail.ncb_decision !== null
  const uploadableMissing = detail.missing_documents.filter((documentType) =>
    UPLOADABLE_DOCUMENT_TYPES.has(documentType),
  )
  // Documents with no upload path yet (photos have their own section).
  const unexplainedMissing = detail.missing_documents.filter(
    (documentType) => !UPLOADABLE_DOCUMENT_TYPES.has(documentType) && documentType !== "PHOTOS",
  )

  return (
    <div className="space-y-6">
      <div className="space-y-3">
        <Link
          to="/claims"
          className="inline-flex items-center gap-1.5 text-sm text-muted-foreground underline-offset-4 hover:text-foreground hover:underline"
        >
          <ArrowLeft aria-hidden="true" className="size-4" />
          Your claims
        </Link>

        {banner?.justFiled ? (
          <div className="flex items-start justify-between gap-3 rounded-xl border border-success/25 bg-success-soft px-4 py-3">
            <div className="flex items-start gap-2.5">
              <CheckCircle2 aria-hidden="true" className="mt-0.5 size-4.5 shrink-0 text-success" />
              <div className="space-y-0.5">
                <p className="text-sm font-medium text-success">
                  Claim filed. Your reference is {detail.claim_id}.
                </p>
                <p className="text-xs leading-relaxed text-success/90">
                  Save this reference. The claims team now has your request.
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setBanner(null)}
              className="rounded-md p-1 text-success/80 hover:bg-success/10 hover:text-success"
              aria-label="Dismiss confirmation"
            >
              <X aria-hidden="true" className="size-4" />
            </button>
          </div>
        ) : null}

        {banner?.uploadWarning ? (
          <div className="flex items-start gap-2.5 rounded-xl border border-warning/25 bg-warning-soft px-4 py-3 text-warning">
            <CircleAlert aria-hidden="true" className="mt-0.5 size-4.5 shrink-0" />
            <p className="text-sm leading-relaxed">
              Your claim was filed, but the photos did not upload. {banner.uploadWarning} Use the
              photo section below to retry.
            </p>
          </div>
        ) : null}
      </div>

      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex items-start gap-3.5">
          <span className="flex size-11 shrink-0 items-center justify-center rounded-xl bg-accent text-accent-foreground">
            <ClaimTypeIcon claimType={detail.claim_type} className="size-5.5" />
          </span>
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-xl font-semibold tracking-[-0.02em] sm:text-2xl">
                {detail.claim_type_label}
              </h1>
              <StatusBadge status={detail.status} label={detail.status_label} />
            </div>
            <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-muted-foreground">
              <span className="font-medium tracking-wide text-foreground">{detail.claim_id}</span>
              <span className="flex items-center gap-1">
                <CalendarDays aria-hidden="true" className="size-3.5" />
                Incident {formatDate(detail.incident_date)}
              </span>
              <span>Filed {formatDate(detail.created_at)}</span>
            </p>
          </div>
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

      <NextActionCard
        owner={detail.next_action.owner}
        text={detail.next_action.text}
        actionTarget={actionTarget}
        isTheft={isTheft}
      />

      {showDecisionCard ? (
        <NcbDecisionCard
          claimId={detail.claim_id}
          estimatedPayableInr={detail.estimated_payable_inr}
          ncbAtStakeInr={detail.ncb_at_stake_inr}
          decided={detail.ncb_decision}
          onDecided={claim.reload}
        />
      ) : null}

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_19rem] lg:items-start">
        <div className="space-y-5">
          <Card>
            <CardHeader>
              <CardTitle>Claim timeline</CardTitle>
              <CardDescription>Everything the claims team has shared with you.</CardDescription>
            </CardHeader>
            <CardContent>
              <Timeline events={detail.timeline} />
            </CardContent>
          </Card>

          <Card id="photos" className="scroll-mt-24">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Camera aria-hidden="true" className="size-4 text-muted-foreground" />
                {isTheft ? "CCTV or photos" : "Damage photos"}
                <Badge variant="outline" className="h-5 px-1.5 text-[0.68rem] text-muted-foreground">
                  {detail.photos.length}
                </Badge>
              </CardTitle>
              <CardDescription>
                {isTheft
                  ? "Upload screenshots from CCTV, dashcam, doorbell or parking footage showing the vehicle being taken."
                  : "Clear photos of each damaged part help the reviewer approve the claim faster."}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {detail.photos.length > 0 ? <PhotoGallery photos={detail.photos} /> : null}
              {config.data ? (
                <AddPhotosCard
                  claimId={detail.claim_id}
                  uploadedCount={detail.photos.length}
                  maxPhotos={config.data.max_photos_per_claim}
                  maxBytes={config.data.max_upload_bytes}
                  onUploaded={claim.reload}
                  variant={detail.photos.length > 0 ? "compact" : "blank"}
                />
              ) : null}
            </CardContent>
          </Card>

          <Card id="documents" className="scroll-mt-24">
            <CardHeader>
              <CardTitle>Documents</CardTitle>
              <CardDescription>
                What we have, and what the claims team still needs for this claim type.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <ul className="divide-y divide-border">
                {detail.documents.map((document) => (
                  <li key={document.document_type} className="flex items-center gap-3 py-2.5 first:pt-0 last:pb-0">
                    {document.submitted ? (
                      <CheckCircle2 aria-hidden="true" className="size-4.5 shrink-0 text-success" />
                    ) : (
                      <Circle aria-hidden="true" className="size-4.5 shrink-0 text-muted-foreground/60" />
                    )}
                    <span className="flex-1 text-sm text-foreground">{document.label}</span>
                    <span className="flex items-center gap-2">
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
                          "text-xs font-medium",
                          document.submitted ? "text-success" : "text-muted-foreground",
                        )}
                      >
                        {document.submitted
                          ? document.source === "derived"
                            ? "Added from photos"
                            : "Received"
                          : "Not yet added"}
                      </span>
                    </span>
                  </li>
                ))}
              </ul>
              {unexplainedMissing.length > 0 ? (
                <p className="mt-4 flex items-start gap-2 rounded-lg bg-warning-soft px-3 py-2.5 text-xs leading-relaxed text-warning">
                  <CircleAlert aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
                  Some required documents are missing. The claims team will tell you how to send
                  them.
                </p>
              ) : null}
              {!isTerminal && config.data &&
              (uploadableMissing.length > 0 || detail.uploaded_documents.length > 0) ? (
                <div className="mt-4 border-t border-border pt-4">
                  <DocumentUploadSection
                    claimId={detail.claim_id}
                    documents={detail.documents}
                    missingDocuments={detail.missing_documents}
                    uploadedDocuments={detail.uploaded_documents}
                    maxBytes={config.data.max_upload_bytes}
                    onUploaded={claim.reload}
                  />
                </div>
              ) : null}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>{isTheft ? "Vehicle value estimate" : "Garage repair estimate"}</CardTitle>
              <CardDescription>
                {isTheft
                  ? "The insured value being assessed. This is not the approved settlement amount."
                  : "The garage's gross estimate. This is not the approved settlement amount."}
              </CardDescription>
            </CardHeader>
            <CardContent>
              {detail.estimate_lines.length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-border text-left text-xs text-muted-foreground">
                        <th scope="col" className="pb-2 pr-3 font-medium">
                          Item
                        </th>
                        <th scope="col" className="pb-2 pr-3 font-medium">
                          Part
                        </th>
                        <th scope="col" className="pb-2 text-right font-medium">
                          Amount
                        </th>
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
                    </tfoot>
                  </table>
                </div>
              ) : (
                <p className="text-sm leading-relaxed text-muted-foreground">
                  {isTheft
                    ? "No repair estimate has been recorded. A stolen vehicle is assessed on its insured value."
                    : "No estimate has been recorded yet. The garage can share one with the claims team."}
                </p>
              )}
              {detail.estimated_payable_inr !== null ? (
                <div className="mt-4 rounded-lg bg-success-soft px-3.5 py-3">
                  <p className="flex items-baseline justify-between gap-3">
                    <span className="text-xs font-medium text-success/90">
                      Estimated payout
                    </span>
                    <span className="text-base font-semibold text-success tabular-nums">
                      {formatInr(detail.estimated_payable_inr)}
                    </span>
                  </p>
                  {detail.decision_reason ? (
                    <p className="mt-1 text-xs leading-relaxed text-success/90">
                      {detail.decision_reason}
                    </p>
                  ) : null}
                </div>
              ) : null}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>What happened</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-sm leading-relaxed text-foreground">{detail.description}</p>
              <Separator />
              <dl className="grid gap-3 text-sm sm:grid-cols-2">
                <div>
                  <dt className="text-xs text-muted-foreground">Garage</dt>
                  <dd className="mt-0.5 flex items-center gap-1.5 text-foreground">
                    <Wrench aria-hidden="true" className="size-3.5 text-muted-foreground" />
                    {detail.garage?.name ?? "None"}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-muted-foreground">Location</dt>
                  <dd className="mt-0.5 flex items-center gap-1.5 text-foreground">
                    <MapPin aria-hidden="true" className="size-3.5 text-muted-foreground" />
                    {detail.garage?.city ?? "Vehicle reported stolen"}
                  </dd>
                </div>
              </dl>
            </CardContent>
          </Card>
        </div>

        <aside className="space-y-4">
          <Card size="sm">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-sm">
                <ShieldCheck aria-hidden="true" className="size-4 text-primary" />
                Policy
              </CardTitle>
            </CardHeader>
            <CardContent>
              <dl className="space-y-2.5 text-sm">
                <MetaRow label="Policy no." value={detail.policy.policy_no} />
                <MetaRow label="Vehicle" value={detail.policy.make_model} />
                <MetaRow label="Registration" value={detail.policy.reg_no} />
                <MetaRow label="Cover ends" value={formatDate(detail.policy.end_date)} />
                <MetaRow label="IDV" value={formatInr(detail.policy.idv_inr)} />
                {detail.policy.zero_dep_addon ? (
                  <MetaRow label="Add-on" value="Zero depreciation" />
                ) : null}
              </dl>
            </CardContent>
          </Card>

          <Card size="sm">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-sm">
                <Wrench aria-hidden="true" className="size-4 text-primary" />
                Garage
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {detail.garage ? (
                <>
                  <p className="text-sm font-medium text-foreground">{detail.garage.name}</p>
                  <p className="text-xs text-muted-foreground">{detail.garage.city}</p>
                  {detail.garage.network ? (
                    <Badge
                      variant="outline"
                      className="h-5 w-fit rounded-full border-success/25 bg-success-soft px-2 text-[0.68rem] font-medium text-success"
                    >
                      Cashless network garage
                    </Badge>
                  ) : (
                    <Badge
                      variant="outline"
                      className="h-5 w-fit rounded-full border-border bg-muted px-2 text-[0.68rem] font-medium text-muted-foreground"
                    >
                      Reimbursement garage
                    </Badge>
                  )}
                </>
              ) : (
                <>
                  <p className="text-sm font-medium text-foreground">No garage</p>
                  <p className="text-xs leading-relaxed text-muted-foreground">
                    The vehicle is reported stolen, so no repair garage is involved.
                  </p>
                </>
              )}
            </CardContent>
          </Card>

          <Card size="sm">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-sm">
                <FileText aria-hidden="true" className="size-4 text-primary" />
                Claim record
              </CardTitle>
            </CardHeader>
            <CardContent>
              <dl className="space-y-2.5 text-sm">
                <MetaRow label="Reference" value={detail.claim_id} />
                <MetaRow label="Filed" value={formatDateTime(detail.created_at)} />
                <MetaRow label="Last update" value={formatDateTime(detail.updated_at)} />
                <MetaRow label="Status" value={detail.status_label} />
              </dl>
            </CardContent>
          </Card>
        </aside>
      </div>
    </div>
  )
}

function NextActionCard({
  owner,
  text,
  actionTarget,
  isTheft,
}: {
  owner: string | null
  text: string | null
  actionTarget: string | null
  isTheft: boolean
}) {
  const isCustomer = owner === "customer"
  return (
    <div
      className={cn(
        "rounded-xl border px-4 py-4 sm:px-5",
        isCustomer ? "border-primary/30 bg-accent/50" : "border-info/25 bg-info-soft",
      )}
    >
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex items-start gap-3">
          <span
            className={cn(
              "mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-full",
              isCustomer ? "bg-primary text-primary-foreground" : "bg-info text-white",
            )}
          >
            {isCustomer ? (
              <Check aria-hidden="true" className="size-4" />
            ) : (
              <Clock aria-hidden="true" className="size-4" />
            )}
          </span>
          <div className="space-y-0.5">
            <p
              className={cn(
                "text-xs font-medium tracking-[0.08em] uppercase",
                isCustomer ? "text-primary" : "text-info",
              )}
            >
              {isCustomer ? "Needs you" : "With the claims team"}
            </p>
            <p className="text-sm leading-relaxed font-medium text-foreground">
              {text ?? "No action is needed from you right now."}
            </p>
          </div>
        </div>
        {isCustomer && actionTarget ? (
          <Button asChild size="sm" className="w-fit shrink-0">
            <a href={actionTarget}>
              {actionTarget === "#photos"
                ? isTheft
                  ? "Add CCTV evidence"
                  : "Add photos"
                : actionTarget === "#decision"
                  ? "Review decision"
                  : "Check documents"}
            </a>
          </Button>
        ) : null}
      </div>
    </div>
  )
}

function PhotoGallery({ photos }: { photos: Photo[] }) {
  return (
    <ul className="grid grid-cols-2 gap-2.5 sm:grid-cols-3">
      {photos.map((photo) => (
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
              <span className="truncate text-[0.7rem] text-muted-foreground">{photo.filename}</span>
              <span className="shrink-0 text-[0.68rem] text-muted-foreground tabular-nums">
                {formatFileSize(photo.size_bytes)}
              </span>
            </span>
          </a>
        </li>
      ))}
    </ul>
  )
}

function AddPhotosCard({
  claimId,
  uploadedCount,
  maxPhotos,
  maxBytes,
  onUploaded,
  variant,
}: {
  claimId: string
  uploadedCount: number
  maxPhotos: number
  maxBytes: number
  onUploaded: () => void
  variant: "compact" | "blank"
}) {
  const [files, setFiles] = useState<File[]>([])
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [done, setDone] = useState(false)
  const remaining = Math.max(0, maxPhotos - uploadedCount)

  async function handleUpload() {
    if (files.length === 0) return
    setUploading(true)
    setError(null)
    setDone(false)
    try {
      await api.uploadPhotos(claimId, files)
      setFiles([])
      setDone(true)
      onUploaded()
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? caught.message
          : "The photos did not upload. Check your connection and try again.",
      )
    } finally {
      setUploading(false)
    }
  }

  if (remaining === 0) {
    return (
      <p className="rounded-lg bg-muted/60 px-3 py-2.5 text-xs text-muted-foreground">
        This claim has the maximum of {maxPhotos} photos.
      </p>
    )
  }

  return (
    <div className="space-y-3 border-t border-border pt-4 first:border-t-0 first:pt-0">
      <PhotoPicker
        files={files}
        onChange={setFiles}
        remaining={remaining}
        maxBytes={maxBytes}
        disabled={uploading}
        variant={variant}
        hint={`JPEG, PNG or WebP. ${remaining} ${remaining === 1 ? "slot" : "slots"} left on this claim.`}
      />

      {error ? (
        <p className="rounded-lg bg-destructive/10 px-3 py-2 text-xs leading-relaxed text-destructive" role="alert">
          {error}
        </p>
      ) : null}

      {done ? (
        <p className="flex items-center gap-2 rounded-lg bg-success-soft px-3 py-2 text-xs font-medium text-success">
          <CheckCircle2 aria-hidden="true" className="size-4" />
          Photos uploaded. The claims team will see them.
        </p>
      ) : null}

      {files.length > 0 ? (
        <Button type="button" size="sm" onClick={handleUpload} disabled={uploading}>
          {uploading ? (
            <>
              <LoaderCircle className="animate-spin" aria-hidden="true" />
              Uploading
            </>
          ) : (
            <>
              <Upload aria-hidden="true" />
              Upload {files.length} {files.length === 1 ? "photo" : "photos"}
            </>
          )}
        </Button>
      ) : null}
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

