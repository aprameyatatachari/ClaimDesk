import { useState, type FormEvent } from "react"
import { ArrowRight, LoaderCircle } from "lucide-react"

import { api, ApiError } from "@/shared/api/client"
import { Button } from "@/shared/ui/button"
import { Input } from "@/shared/ui/input"
import { Label } from "@/shared/ui/label"
import { ErrorPanel } from "@/shared/components/ErrorPanel"
import { useSession } from "@/features/session/use-session"

interface PolicyLookupFormProps {
  demoMode: boolean
  onVerified: () => void
}

export function PolicyLookupForm({ demoMode, onVerified }: PolicyLookupFormProps) {
  const { signIn } = useSession()
  const [policyNo, setPolicyNo] = useState("")
  const [registration, setRegistration] = useState("")
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      const session = await api.lookupPolicy(policyNo, registration)
      signIn(session.policy)
      onVerified()
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? caught.message
          : "We could not verify that policy. Check both values and try again.",
      )
    } finally {
      setSubmitting(false)
    }
  }

  function fillDemo() {
    setPolicyNo("MP-1001")
    setRegistration("KA-01-AB-1234")
    setError(null)
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-5" noValidate>
      <div className="space-y-2">
        <Label htmlFor="policy-no">Policy number</Label>
        <Input
          id="policy-no"
          name="policyNo"
          value={policyNo}
          onChange={(event) => setPolicyNo(event.target.value.toUpperCase())}
          placeholder="MP-1001"
          autoComplete="off"
          spellCheck={false}
          required
          className="h-10 font-medium tracking-wide"
          disabled={submitting}
        />
      </div>

      <div className="space-y-2">
        <Label htmlFor="registration">Vehicle registration</Label>
        <Input
          id="registration"
          name="registration"
          value={registration}
          onChange={(event) => setRegistration(event.target.value.toUpperCase())}
          placeholder="KA-01-AB-1234"
          autoComplete="off"
          spellCheck={false}
          required
          className="h-10 font-medium tracking-wide"
          disabled={submitting}
        />
        <p className="text-xs text-muted-foreground">
          Use the registration on the policy, not the policy number alone.
        </p>
      </div>

      {error ? <ErrorPanel title="Policy not found" message={error} /> : null}

      <Button type="submit" size="lg" className="h-10 w-full" disabled={submitting}>
        {submitting ? (
          <>
            <LoaderCircle className="animate-spin" aria-hidden="true" />
            Checking policy
          </>
        ) : (
          <>
            Continue
            <ArrowRight aria-hidden="true" />
          </>
        )}
      </Button>

      {demoMode ? (
        <button
          type="button"
          onClick={fillDemo}
          className="w-full text-center text-xs text-muted-foreground underline-offset-4 hover:text-foreground hover:underline"
        >
          Use a demo policy and vehicle
        </button>
      ) : null}
    </form>
  )
}
