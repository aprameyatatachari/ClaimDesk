import { useState, type FormEvent } from "react"
import { ArrowRight, LoaderCircle } from "lucide-react"
import { useNavigate } from "react-router-dom"

import { Button } from "@/shared/ui/button"
import { Input } from "@/shared/ui/input"
import { Label } from "@/shared/ui/label"

export function ClaimIdLookupForm() {
  const navigate = useNavigate()
  const [claimId, setClaimId] = useState("")
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const reference = claimId.trim().toUpperCase()
    if (reference.length < 3) {
      setError("Enter the claim reference from your filing confirmation, for example CL-0201.")
      return
    }
    setError(null)
    setSubmitting(true)
    navigate(`/track/${encodeURIComponent(reference)}`)
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4" noValidate>
      <div className="space-y-2">
        <Label htmlFor="claim-reference">Claim reference</Label>
        <Input
          id="claim-reference"
          name="claimReference"
          value={claimId}
          onChange={(event) => {
            setClaimId(event.target.value.toUpperCase())
            setError(null)
          }}
          placeholder="CL-0201"
          autoComplete="off"
          spellCheck={false}
          className="h-10 font-medium tracking-wide"
          disabled={submitting}
          aria-invalid={Boolean(error)}
        />
        {error ? (
          <p className="text-xs text-destructive" role="alert">
            {error}
          </p>
        ) : (
          <p className="text-xs text-muted-foreground">
            You do not need the policy number for a status check.
          </p>
        )}
      </div>

      <Button type="submit" className="h-10 w-full" disabled={submitting}>
        {submitting ? (
          <>
            <LoaderCircle className="animate-spin" aria-hidden="true" />
            Opening claim
          </>
        ) : (
          <>
            Check status
            <ArrowRight aria-hidden="true" />
          </>
        )}
      </Button>
    </form>
  )
}
