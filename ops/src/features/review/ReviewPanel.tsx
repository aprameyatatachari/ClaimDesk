import { useState, type FormEvent } from "react"
import { CheckCircle2, LoaderCircle, Lock, MessageSquare, Save, XCircle } from "lucide-react"

import { api, ApiError } from "@/shared/api/client"
import type { ClaimStatus, OpsClaimDetail } from "@/shared/api/types"
import { Button } from "@/shared/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/ui/card"
import { Input } from "@/shared/ui/input"
import { Label } from "@/shared/ui/label"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/shared/ui/select"
import { Textarea } from "@/shared/ui/textarea"
import { CLAIM_STATUSES } from "@/shared/lib/claim-status"
import { buildClaimUpdate, NO_ACTION, rejectionForm } from "@/features/review/update-payload"

interface ReviewPanelProps {
  claim: OpsClaimDetail
  nextActionTypes: Array<{ value: string; label: string }>
  onSaved: () => void
}

export function ReviewPanel({ claim, nextActionTypes, onSaved }: ReviewPanelProps) {
  const [status, setStatus] = useState<ClaimStatus>(claim.status)
  const [owner, setOwner] = useState<string>(claim.next_action.owner ?? NO_ACTION)
  const [actionType, setActionType] = useState<string>(claim.next_action.type ?? NO_ACTION)
  const [actionText, setActionText] = useState(claim.next_action.text ?? "")
  const [publicMessage, setPublicMessage] = useState("")
  const [internalNote, setInternalNote] = useState("")
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [saved, setSaved] = useState(false)

  const statusChanged = status !== claim.status
  const payload = buildClaimUpdate(claim, {
    status,
    owner,
    actionType,
    actionText,
    publicMessage,
    internalNote,
  })
  const dirty = Object.keys(payload).length > 0

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!dirty) {
      setError("Nothing has changed yet.")
      return
    }
    setSaving(true)
    setError(null)
    setSaved(false)

    try {
      await api.updateClaim(claim.claim_id, payload)
      setSaved(true)
      setPublicMessage("")
      setInternalNote("")
      onSaved()
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? caught.message
          : "The update could not be saved. Check the fields and try again.",
      )
    } finally {
      setSaving(false)
    }
  }

  function handleRejectPreset() {
    const preset = rejectionForm()
    setStatus(preset.status)
    setOwner(preset.owner)
    setActionType(preset.actionType)
    setActionText(preset.actionText)
    setPublicMessage(preset.publicMessage)
    setSaved(false)
    setError(null)
  }

  return (
    <Card className="ring-foreground/12">
      <CardHeader>
        <CardTitle>Review decision</CardTitle>
        <CardDescription>
          Status and next-step changes are appended to the audit trail and shown in the customer's
          tracker when public.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-5" noValidate>
          <div className="space-y-1.5">
            <Label htmlFor="review-status">Status</Label>
            <Select value={status} onValueChange={(value) => setStatus(value as ClaimStatus)}>
              <SelectTrigger id="review-status" className="h-9 w-full">
                <SelectValue placeholder="Choose status" />
              </SelectTrigger>
              <SelectContent>
                {CLAIM_STATUSES.map((option) => (
                  <SelectItem key={option.value} value={option.value}>
                    {option.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {statusChanged ? (
              <p className="text-xs leading-relaxed text-muted-foreground">
                Changing status resets reminder counters. Leave the public message empty to send the
                standard wording for this status.
              </p>
            ) : null}
          </div>

          <fieldset className="space-y-3 rounded-lg border border-border p-3">
            <legend className="px-1 text-xs font-medium tracking-[0.06em] text-muted-foreground uppercase">
              Next action
            </legend>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="review-owner" className="text-xs">
                  Owner
                </Label>
                <Select value={owner} onValueChange={setOwner}>
                  <SelectTrigger id="review-owner" className="h-9 w-full">
                    <SelectValue placeholder="Owner" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="customer">Customer</SelectItem>
                    <SelectItem value="ops">Ops</SelectItem>
                    <SelectItem value={NO_ACTION}>No next action</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="review-action-type" className="text-xs">
                  Type
                </Label>
                <Select
                  value={actionType}
                  onValueChange={setActionType}
                  disabled={owner === NO_ACTION}
                >
                  <SelectTrigger id="review-action-type" className="h-9 w-full">
                    <SelectValue placeholder="Action type" />
                  </SelectTrigger>
                  <SelectContent>
                    {nextActionTypes.map((option) => (
                      <SelectItem key={option.value} value={option.value}>
                        {option.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="review-action-text" className="text-xs">
                What is needed
              </Label>
              <Input
                id="review-action-text"
                value={actionText}
                onChange={(event) => setActionText(event.target.value)}
                placeholder="Upload a photo of the boot lid."
                maxLength={300}
                disabled={owner === NO_ACTION}
                className="h-9"
              />
            </div>
          </fieldset>

          <div className="space-y-1.5">
            <Label htmlFor="review-public-message" className="flex items-center gap-1.5">
              <MessageSquare aria-hidden="true" className="size-3.5 text-muted-foreground" />
              Public message
            </Label>
            <Textarea
              id="review-public-message"
              value={publicMessage}
              onChange={(event) => setPublicMessage(event.target.value)}
              placeholder="Shown in the customer's tracker."
              rows={3}
              maxLength={1000}
            />
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="review-internal-note" className="flex items-center gap-1.5">
              <Lock aria-hidden="true" className="size-3.5 text-warning" />
              Internal note
            </Label>
            <Textarea
              id="review-internal-note"
              value={internalNote}
              onChange={(event) => setInternalNote(event.target.value)}
              placeholder="Only the claims team sees this."
              rows={3}
              maxLength={2000}
              className="border-warning/40 focus-visible:border-warning focus-visible:ring-warning/20"
            />
            <p className="text-xs leading-relaxed text-muted-foreground">
              Internal notes never appear in the customer app, even when the claim has a new event.
            </p>
          </div>

          {error ? (
            <p className="rounded-lg bg-destructive/10 px-3 py-2 text-xs leading-relaxed text-destructive" role="alert">
              {error}
            </p>
          ) : null}

          {saved ? (
            <p className="flex items-center gap-2 rounded-lg bg-success-soft px-3 py-2 text-xs font-medium text-success">
              <CheckCircle2 aria-hidden="true" className="size-4" />
              Update saved and added to the audit trail.
            </p>
          ) : null}

          <div className="flex flex-col gap-2 sm:flex-row-reverse">
            <Button type="submit" className="flex-1" disabled={saving || !dirty}>
              {saving ? (
                <>
                  <LoaderCircle className="animate-spin" aria-hidden="true" />
                  Saving
                </>
              ) : (
                <>
                  <Save aria-hidden="true" />
                  Save update
                </>
              )}
            </Button>
            {claim.status !== "REJECTED" ? (
              <Button
                type="button"
                variant="outline"
                className="flex-1 border-destructive/30 text-destructive hover:bg-destructive/10 hover:text-destructive"
                onClick={handleRejectPreset}
              >
                <XCircle aria-hidden="true" />
                Reject claim
              </Button>
            ) : null}
          </div>
        </form>
      </CardContent>
    </Card>
  )
}
