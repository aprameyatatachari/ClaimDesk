import { useNavigate } from "react-router-dom"
import { Camera, ClipboardCheck, FileSearch } from "lucide-react"

import { api } from "@/shared/api/client"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/ui/card"
import { useAsyncData } from "@/shared/lib/use-async-data"
import { PolicyLookupForm } from "@/features/session/PolicyLookupForm"
import { ClaimIdLookupForm } from "@/features/session/ClaimIdLookupForm"
import { useSession } from "@/features/session/use-session"

const steps = [
  {
    icon: FileSearch,
    title: "Verify the policy",
    body: "Match the policy number with the car's registration. No account or password.",
  },
  {
    icon: Camera,
    title: "Tell us what happened",
    body: "Pick the claim type, add the garage estimate and photographs of the damage.",
  },
  {
    icon: ClipboardCheck,
    title: "Follow the next step",
    body: "The tracker shows what the reviewer needs and when the claim moves forward.",
  },
]

export function LookupPage() {
  const navigate = useNavigate()
  const { policy } = useSession()
  const config = useAsyncData(() => api.getConfig(), [])

  function handleVerified() {
    navigate("/claims")
  }

  return (
    <div className="space-y-12">
      {policy ? (
        <div className="flex flex-col gap-3 rounded-xl border border-info/25 bg-info-soft px-4 py-3 text-sm text-info sm:flex-row sm:items-center sm:justify-between">
          <span>
            You are verified for policy <strong className="font-semibold">{policy.policy_no}</strong>.
          </span>
          <button
            type="button"
            className="w-fit text-sm font-medium underline underline-offset-4"
            onClick={() => navigate("/claims")}
          >
            Go to your claims
          </button>
        </div>
      ) : null}

      <div className="grid items-start gap-10 lg:grid-cols-[1.08fr_0.92fr] lg:gap-16">
        <section className="space-y-8">
          <div className="space-y-4">
            <h1 className="max-w-xl text-4xl leading-[1.08] font-semibold tracking-[-0.03em] text-balance sm:text-[2.75rem]">
              Your claim, in one place.
            </h1>
            <p className="max-w-lg text-[1.05rem] leading-relaxed text-muted-foreground">
              File a car claim, add damage photos and see exactly what happens next. The same
              record is on the claims team's desk, so you are not chasing updates by phone.
            </p>
          </div>

          <ol className="space-y-5">
            {steps.map((step, index) => (
              <li key={step.title} className="flex gap-4">
                <span className="mt-0.5 flex size-9 shrink-0 items-center justify-center rounded-full border border-border bg-card">
                  <step.icon aria-hidden="true" className="size-4 text-primary" />
                </span>
                <div className="space-y-1">
                  <p className="text-sm font-medium text-foreground">
                    <span className="mr-2 text-muted-foreground tabular-nums">{index + 1}.</span>
                    {step.title}
                  </p>
                  <p className="max-w-md text-sm leading-relaxed text-muted-foreground">
                    {step.body}
                  </p>
                </div>
              </li>
            ))}
          </ol>

          <div className="rounded-xl border border-border bg-card px-4 py-3 text-sm leading-relaxed text-muted-foreground">
            <strong className="font-medium text-foreground">Already filed?</strong> Enter your
            claim reference to see its status, or verify the policy again to reopen the full claim
            and add evidence.
          </div>
        </section>

        <div className="space-y-5">
          <Card className="shadow-sm">
            <CardHeader>
              <CardTitle>Find your policy</CardTitle>
              <CardDescription>
                Enter the policy number and the registration shown on the policy.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <PolicyLookupForm
                demoMode={config.data?.demo_mode ?? false}
                onVerified={handleVerified}
              />
            </CardContent>
          </Card>

          <Card className="shadow-sm">
            <CardHeader>
              <CardTitle>Check a claim by reference</CardTitle>
              <CardDescription>
                Already have a claim number? See its status and public updates without entering the
                policy details.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <ClaimIdLookupForm />
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
