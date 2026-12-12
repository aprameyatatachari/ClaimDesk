import { useState, type FormEvent, type ReactNode } from "react"
import { Link, useNavigate } from "react-router-dom"
import {
  ArrowLeft,
  Camera,
  Check,
  ChevronRight,
  CircleAlert,
  FileText,
  LoaderCircle,
  MapPin,
  ReceiptText,
  ShieldCheck,
  Wrench,
} from "lucide-react"

import { api, ApiError } from "@/shared/api/client"
import type { ClaimType, DocumentType, Garage } from "@/shared/api/types"
import { Badge } from "@/shared/ui/badge"
import { Button } from "@/shared/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/ui/card"
import { Checkbox } from "@/shared/ui/checkbox"
import { Input } from "@/shared/ui/input"
import { Label } from "@/shared/ui/label"
import { Textarea } from "@/shared/ui/textarea"
import { cn } from "@/shared/lib/utils"
import { formatDate, formatInr } from "@/shared/lib/format"
import { useAsyncData } from "@/shared/lib/use-async-data"
import { ClaimTypeIcon } from "@/shared/components/ClaimTypeIcon"
import { ErrorPanel } from "@/shared/components/ErrorPanel"
import { PageLoading } from "@/shared/components/PageLoading"
import { useSession } from "@/features/session/use-session"
import { DocumentChecklist } from "@/features/filing/DocumentChecklist"
import { EstimateLinesEditor } from "@/features/filing/EstimateLinesEditor"
import { PhotoPicker } from "@/features/filing/PhotoPicker"
import {
  draftToPayload,
  emptyDraft,
  estimateTotalInr,
  newEstimateLine,
  showsRepairEstimate,
  validateDraft,
  type ClaimDraft,
  type DraftValidation,
} from "@/features/filing/claim-form"

const CLAIM_TYPE_HINTS: Record<ClaimType, string> = {
  accident: "Collision, parking damage or a knock",
  theft: "Vehicle stolen or attempted theft",
  flood: "Water damage or a natural calamity",
  glass: "Cracked windscreen or window",
}

function FormSection({
  step,
  title,
  description,
  children,
  id,
}: {
  step: number
  title: string
  description: string
  children: ReactNode
  id?: string
}) {
  return (
    <Card id={id} className="scroll-mt-24">
      <CardHeader>
        <div className="flex items-start gap-3">
          <span className="mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-full bg-primary/10 text-xs font-semibold text-primary tabular-nums">
            {step}
          </span>
          <div className="space-y-1">
            <CardTitle>{title}</CardTitle>
            <CardDescription className="leading-relaxed">{description}</CardDescription>
          </div>
        </div>
      </CardHeader>
      <CardContent>{children}</CardContent>
    </Card>
  )
}

function fieldClass(hasError: boolean): string {
  return hasError ? "border-destructive focus-visible:border-destructive" : ""
}

export function FileClaimPage() {
  const navigate = useNavigate()
  const { policy } = useSession()
  const config = useAsyncData(() => api.getConfig(), [])
  const garages = useAsyncData(() => api.getGarages(), [])
  const [draft, setDraft] = useState<ClaimDraft>(() => ({
    ...emptyDraft(),
    estimate: [newEstimateLine()],
  }))
  const [photos, setPhotos] = useState<File[]>([])
  const [errors, setErrors] = useState<DraftValidation>({})
  const [submitError, setSubmitError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  if (!policy) return null

  if (config.loading || garages.loading) {
    return <PageLoading rows={4} />
  }

  if (config.error || garages.error || !config.data || !garages.data) {
    return (
      <ErrorPanel
        title="Could not open the claim form"
        message={(config.error ?? garages.error)?.message ?? "The form is unavailable right now."}
        onRetry={() => {
          config.reload()
          garages.reload()
        }}
      />
    )
  }

  const settings = config.data
  const garageList = garages.data
  const latestDate = settings.demo_today
  const claimTypeConfig = settings.claim_types.find((entry) => entry.value === draft.claimType)
  const requiredDocuments = claimTypeConfig?.required_documents ?? []
  const isTheft = draft.claimType === "theft"
  const showEstimate = showsRepairEstimate(draft)
  const documentsStep = isTheft ? 2 : 3
  const photosStep = isTheft ? 3 : showEstimate ? 5 : 4
  const declarationsStep = isTheft ? 4 : showEstimate ? 6 : 5
  const preferredGarageId =
    garageList.find((garage) => garage.network)?.garage_id ?? garageList[0]?.garage_id ?? ""
  const garageId = draft.garageId || preferredGarageId
  const selectedGarage = garageList.find((garage) => garage.garage_id === garageId)
  const totalEstimate = estimateTotalInr(draft.estimate)
  const submissionDraft: ClaimDraft = { ...draft, garageId }

  function updateDraft(patch: Partial<ClaimDraft>) {
    setDraft((current) => ({ ...current, ...patch }))
    setSubmitError(null)
    setErrors((current) => {
      const next = { ...current }
      for (const key of Object.keys(patch) as Array<keyof ClaimDraft>) {
        if (key in next) delete next[key as keyof DraftValidation]
      }
      return next
    })
  }

  function handleDocumentsChange(documents: DocumentType[]) {
    updateDraft({
      documents,
      // Drop any hidden estimate so it cannot be filed without the document.
      ...(documents.includes("REPAIR_ESTIMATE") ? {} : { estimate: [] }),
    })
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitError(null)
    const found = validateDraft(submissionDraft, latestDate)
    setErrors(found)
    if (Object.keys(found).length > 0) {
      const first = document.querySelector<HTMLElement>("[data-invalid='true']")
      first?.scrollIntoView({ behavior: "smooth", block: "center" })
      return
    }

    setSubmitting(true)
    try {
      const filed = await api.createClaim(draftToPayload(submissionDraft))
      let uploadWarning: string | null = null
      if (photos.length > 0) {
        try {
          await api.uploadPhotos(filed.claim_id, photos)
        } catch (caught) {
          uploadWarning =
            caught instanceof ApiError
              ? caught.message
              : "Your claim was filed, but the photos did not upload. You can retry from the claim page."
        }
      }
      navigate(`/claims/${encodeURIComponent(filed.claim_id)}`, {
        state: { justFiled: true, uploadWarning },
      })
    } catch (caught) {
      setSubmitError(
        caught instanceof ApiError
          ? caught.message
          : "We could not file the claim. Check the details and try again.",
      )
      setSubmitting(false)
    }
  }

  return (
    <div className="space-y-7">
      <div className="space-y-3">
        <Link
          to="/claims"
          className="inline-flex items-center gap-1.5 text-sm text-muted-foreground underline-offset-4 hover:text-foreground hover:underline"
        >
          <ArrowLeft aria-hidden="true" className="size-4" />
          Your claims
        </Link>
        <div className="space-y-1.5">
          <h1 className="text-2xl font-semibold tracking-[-0.02em] sm:text-3xl">File a claim</h1>
          <p className="max-w-2xl text-sm leading-relaxed text-muted-foreground">
            A claims reviewer starts as soon as you send this.{" "}
            {isTheft
              ? "Add CCTV or dashcam screenshots if you have them now; you can always add more from the tracker."
              : "Add photos if you have them now; you can always add more from the tracker."}
          </p>
        </div>
      </div>

      <form
        onSubmit={handleSubmit}
        noValidate
        className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_20rem] lg:items-start lg:gap-8"
      >
        <div className="space-y-5">
          <FormSection
            step={1}
            title="What happened?"
            description="Tell us the type of damage and when it happened."
          >
            <div className="space-y-6">
              <div className="space-y-2">
                <span className="text-sm font-medium text-foreground">Claim type</span>
                <div className="grid grid-cols-2 gap-2.5" role="group" aria-label="Claim type">
                  {settings.claim_types.map((entry) => {
                    const selected = draft.claimType === entry.value
                    return (
                      <button
                        key={entry.value}
                        type="button"
                        onClick={() => updateDraft({ claimType: entry.value })}
                        aria-pressed={selected}
                        className={cn(
                          "flex flex-col items-start gap-1.5 rounded-xl border p-3 text-left transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring sm:p-3.5",
                          selected
                            ? "border-primary bg-accent/60 text-accent-foreground"
                            : "border-border bg-card text-foreground hover:border-primary/30 hover:bg-muted/40",
                        )}
                      >
                        <ClaimTypeIcon
                          claimType={entry.value}
                          className={cn("size-4.5", selected ? "text-primary" : "text-muted-foreground")}
                        />
                        <span className="text-sm font-medium">{entry.label}</span>
                        <span className="text-xs leading-snug text-muted-foreground">
                          {CLAIM_TYPE_HINTS[entry.value]}
                        </span>
                      </button>
                    )
                  })}
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-1.5" data-invalid={Boolean(errors.incidentDate)}>
                  <Label htmlFor="incident-date">Incident date</Label>
                  <Input
                    id="incident-date"
                    type="date"
                    max={latestDate}
                    value={draft.incidentDate}
                    onChange={(event) => updateDraft({ incidentDate: event.target.value })}
                    aria-invalid={Boolean(errors.incidentDate)}
                    className={fieldClass(Boolean(errors.incidentDate))}
                  />
                  {errors.incidentDate ? (
                    <p className="text-xs text-destructive" role="alert">
                      {errors.incidentDate}
                    </p>
                  ) : (
                    <p className="text-xs text-muted-foreground">
                      The date shown on the policy is not the incident date.
                    </p>
                  )}
                </div>

                <div className="space-y-1.5">
                  <Label>Policy</Label>
                  <div className="flex h-9 items-center gap-2 rounded-lg border border-border bg-muted/50 px-2.5 text-sm">
                    <ShieldCheck aria-hidden="true" className="size-4 shrink-0 text-primary" />
                    <span className="truncate font-medium">{policy.policy_no}</span>
                  </div>
                  <p className="text-xs text-muted-foreground">
                    {policy.make_model} · {policy.reg_no}
                  </p>
                </div>
              </div>

              <div className="space-y-1.5" data-invalid={Boolean(errors.description)}>
                <Label htmlFor="description">What was damaged?</Label>
                <Textarea
                  id="description"
                  value={draft.description}
                  onChange={(event) => updateDraft({ description: event.target.value })}
                  placeholder="For example: the rear bumper and boot lid were dented while the car was parked."
                  rows={4}
                  maxLength={2000}
                  aria-invalid={Boolean(errors.description)}
                  className={fieldClass(Boolean(errors.description))}
                />
                <div className="flex items-center justify-between gap-3">
                  {errors.description ? (
                    <p className="text-xs text-destructive" role="alert">
                      {errors.description}
                    </p>
                  ) : (
                    <p className="text-xs text-muted-foreground">
                      Plain language is fine. Include what you saw and where it happened.
                    </p>
                  )}
                  <span className="shrink-0 text-xs text-muted-foreground tabular-nums">
                    {draft.description.length}/2000
                  </span>
                </div>
              </div>
            </div>
          </FormSection>

          {isTheft ? null : (
            <FormSection
              step={2}
              title="Which garage is handling the repair?"
              description="Choose the garage that gave you the estimate. Network garages support cashless repairs."
            >
              <div className="space-y-2">
                <div
                  className="grid gap-2.5 sm:grid-cols-2"
                  role="radiogroup"
                  aria-label="Garage"
                  data-invalid={Boolean(errors.garageId)}
                >
                  {garageList.map((garage: Garage) => {
                    const selected = garageId === garage.garage_id
                    return (
                      <button
                        key={garage.garage_id}
                        type="button"
                        role="radio"
                        aria-checked={selected}
                        onClick={() => updateDraft({ garageId: garage.garage_id })}
                        className={cn(
                          "relative flex flex-col gap-1 rounded-lg border p-3 text-left transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring",
                          selected
                            ? "border-primary bg-accent/60"
                            : "border-border bg-card hover:border-primary/30 hover:bg-muted/40",
                        )}
                      >
                        <span className="flex items-start justify-between gap-2">
                          <span className="text-sm font-medium text-foreground">{garage.name}</span>
                          {selected ? (
                            <Check aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-primary" />
                          ) : null}
                        </span>
                        <span className="flex items-center gap-1 text-xs text-muted-foreground">
                          <MapPin aria-hidden="true" className="size-3.5" />
                          {garage.city}
                        </span>
                        {garage.network ? (
                          <Badge
                            variant="outline"
                            className="mt-1 h-5 w-fit rounded-full border-success/25 bg-success-soft px-2 text-[0.68rem] font-medium text-success"
                          >
                            Cashless network
                          </Badge>
                        ) : (
                          <Badge
                            variant="outline"
                            className="mt-1 h-5 w-fit rounded-full border-border bg-muted px-2 text-[0.68rem] font-medium text-muted-foreground"
                          >
                            Reimbursement
                          </Badge>
                        )}
                      </button>
                    )
                  })}
                </div>
                {errors.garageId ? (
                  <p className="text-xs text-destructive" role="alert">
                    {errors.garageId}
                  </p>
                ) : null}
              </div>
            </FormSection>
          )}

          <FormSection
            step={documentsStep}
            title="Documents you can share"
            description="A short checklist based on the claim type."
          >
            <DocumentChecklist
              required={requiredDocuments}
              documentTypes={settings.document_types}
              selected={draft.documents}
              onChange={handleDocumentsChange}
            />
          </FormSection>

          {showEstimate ? (
            <FormSection
              step={4}
              title="Garage repair estimate"
              description="Add the garage's line items. Enter the gross amount quoted, before any deductions."
            >
              <EstimateLinesEditor
                lines={draft.estimate}
                partTypes={settings.part_types}
                onChange={(estimate) => updateDraft({ estimate })}
                error={errors.estimate}
              />
              <div className="mt-4 flex items-start gap-2 rounded-lg bg-info-soft px-3 py-2.5 text-xs leading-relaxed text-info">
                <ReceiptText aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
                <span>
                  The gross total is the sum of these lines. It is the garage's estimate, not the
                  approved amount.
                </span>
              </div>
            </FormSection>
          ) : null}

          <FormSection
            step={photosStep}
            title={isTheft ? "CCTV footage or photos" : "Damage photos"}
            description={
              isTheft
                ? "Screenshots of the vehicle being taken help the reviewer verify the theft."
                : "Photos help the reviewer see the damage without a visit."
            }
            id="photos"
          >
            <PhotoPicker
              files={photos}
              onChange={setPhotos}
              remaining={settings.max_photos_per_claim}
              maxBytes={settings.max_upload_bytes}
              disabled={submitting}
              hint={`JPEG, PNG or WebP. Up to ${formatFileSizeLabel(settings.max_upload_bytes)} each, ${settings.max_photos_per_claim} total.`}
            />
            {isTheft ? (
              <div className="mt-4 flex items-start gap-2 rounded-lg bg-info-soft px-3 py-2.5 text-xs leading-relaxed text-info">
                <Camera aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
                <span>
                  Upload screenshots from CCTV, dashcam, doorbell or parking footage if you have
                  them. Clear frames showing the vehicle, number plate or the person taking it are
                  useful evidence.
                </span>
              </div>
            ) : null}
          </FormSection>

          <FormSection
            step={declarationsStep}
            title="Your declarations"
            description="These statements are recorded with the claim."
          >
            <div className="space-y-3.5">
              <DeclarationRow
                id="valid-licence"
                checked={draft.driverHadValidLicence}
                onCheckedChange={(checked) => updateDraft({ driverHadValidLicence: checked })}
                label="The driver held a valid driving licence at the time."
              />
              <DeclarationRow
                id="alcohol"
                checked={draft.alcoholInvolved}
                onCheckedChange={(checked) => updateDraft({ alcoholInvolved: checked })}
                label="Alcohol was involved in the incident."
              />
              <DeclarationRow
                id="commercial"
                checked={draft.commercialUse}
                onCheckedChange={(checked) => updateDraft({ commercialUse: checked })}
                label="The vehicle was being used for hire or commercial purposes."
              />
              <p className="flex items-start gap-2 rounded-lg bg-muted/60 px-3 py-2.5 text-xs leading-relaxed text-muted-foreground">
                <CircleAlert aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
                Giving false information can affect the claim. The reviewer may ask for evidence.
              </p>
            </div>
          </FormSection>
        </div>

        <aside className="space-y-4 lg:sticky lg:top-24">
          <Card>
            <CardHeader>
              <CardTitle>Claim summary</CardTitle>
              <CardDescription>Check this before you file.</CardDescription>
            </CardHeader>
            <CardContent>
              <dl className="space-y-3 text-sm">
                <SummaryRow label="Policy" value={policy.policy_no} />
                <SummaryRow label="Vehicle" value={`${policy.make_model} · ${policy.reg_no}`} />
                <SummaryRow label="Claim type" value={claimTypeConfig?.label ?? draft.claimType} />
                <SummaryRow
                  label="Incident date"
                  value={draft.incidentDate ? formatDate(draft.incidentDate) : "Not set"}
                />
                <SummaryRow
                  label="Garage"
                  value={
                    isTheft
                      ? "None — vehicle reported stolen"
                      : selectedGarage
                        ? `${selectedGarage.name}, ${selectedGarage.city}`
                        : "Not chosen"
                  }
                />
                <SummaryRow
                  label={isTheft ? "CCTV/photos" : "Photos"}
                  value={`${photos.length} attached`}
                />
                {showEstimate ? (
                  <SummaryRow label="Estimate" value={formatInr(totalEstimate)} strong />
                ) : null}
              </dl>

              <div className="mt-5 space-y-3 border-t border-border pt-4">
                {submitError ? (
                  <p className="rounded-lg bg-destructive/10 px-3 py-2 text-xs leading-relaxed text-destructive" role="alert">
                    {submitError}
                  </p>
                ) : null}
                <Button type="submit" size="lg" className="h-10 w-full" disabled={submitting}>
                  {submitting ? (
                    <>
                      <LoaderCircle className="animate-spin" aria-hidden="true" />
                      Filing your claim
                    </>
                  ) : (
                    <>
                      File claim
                      <ChevronRight aria-hidden="true" />
                    </>
                  )}
                </Button>
                <p className="text-xs leading-relaxed text-muted-foreground">
                  You will see the reference number and every public update on the next screen.
                </p>
              </div>
            </CardContent>
          </Card>

          <div className="rounded-xl border border-border bg-card px-4 py-3">
            <p className="flex items-center gap-2 text-xs font-medium tracking-[0.06em] text-muted-foreground uppercase">
              <Wrench aria-hidden="true" className="size-3.5" />
              What happens next
            </p>
            <ol className="mt-2 space-y-1.5 text-xs leading-relaxed text-muted-foreground">
              <li className="flex gap-2">
                <Camera aria-hidden="true" className="mt-0.5 size-3.5 shrink-0" />
                A reviewer checks the photos{showEstimate ? " and estimate" : ""}.
              </li>
              <li className="flex gap-2">
                <FileText aria-hidden="true" className="mt-0.5 size-3.5 shrink-0" />
                We ask for anything missing in the tracker.
              </li>
            </ol>
          </div>
        </aside>
      </form>
    </div>
  )
}

function SummaryRow({ label, value, strong }: { label: string; value: string; strong?: boolean }) {
  return (
    <div className="flex items-start justify-between gap-3">
      <dt className="shrink-0 text-muted-foreground">{label}</dt>
      <dd
        className={cn(
          "text-right leading-snug",
          strong ? "font-semibold text-foreground tabular-nums" : "text-foreground",
        )}
      >
        {value}
      </dd>
    </div>
  )
}

function DeclarationRow({
  id,
  checked,
  onCheckedChange,
  label,
}: {
  id: string
  checked: boolean
  onCheckedChange: (checked: boolean) => void
  label: string
}) {
  return (
    <Label htmlFor={id} className="flex cursor-pointer items-start gap-3 text-sm font-normal leading-relaxed">
      <Checkbox
        id={id}
        checked={checked}
        onCheckedChange={(value) => onCheckedChange(value === true)}
        className="mt-0.5"
      />
      <span>{label}</span>
    </Label>
  )
}

function formatFileSizeLabel(bytes: number): string {
  if (bytes >= 1024 * 1024) return `${Math.round(bytes / (1024 * 1024))} MB`
  return `${Math.round(bytes / 1024)} KB`
}

