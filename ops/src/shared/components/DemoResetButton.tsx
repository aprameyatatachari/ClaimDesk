import { useState } from "react"
import { LoaderCircle, RotateCcw } from "lucide-react"

import { api, ApiError } from "@/shared/api/client"
import { Button } from "@/shared/ui/button"
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/shared/ui/dialog"

export function DemoResetButton({ compact = false }: { compact?: boolean }) {
  const [open, setOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleReset() {
    setBusy(true)
    setError(null)
    try {
      await api.resetDemo()
      window.location.assign("/")
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? caught.message
          : "The demo data could not be reset. Check the API and try again.",
      )
      setBusy(false)
    }
  }

  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        if (!busy) {
          setOpen(next)
          if (!next) setError(null)
        }
      }}
    >
      <DialogTrigger asChild>
        <Button
          type="button"
          variant="outline"
          size={compact ? "sm" : "default"}
          className={compact ? "justify-start" : "w-full justify-start"}
        >
          <RotateCcw aria-hidden="true" />
          Reset demo
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Reset the demo?</DialogTitle>
          <DialogDescription className="leading-relaxed">
            This restores the 13 seed claims exactly as supplied, and removes every claim filed in
            this demo, all uploaded photos, sessions and audit events. It cannot be undone.
          </DialogDescription>
        </DialogHeader>

        {error ? (
          <p className="rounded-lg bg-destructive/10 px-3 py-2 text-sm leading-relaxed text-destructive" role="alert">
            {error}
          </p>
        ) : null}

        <DialogFooter>
          <DialogClose asChild>
            <Button type="button" variant="outline" disabled={busy}>
              Keep working
            </Button>
          </DialogClose>
          <Button type="button" variant="destructive" onClick={handleReset} disabled={busy}>
            {busy ? (
              <>
                <LoaderCircle className="animate-spin" aria-hidden="true" />
                Resetting
              </>
            ) : (
              <>
                <RotateCcw aria-hidden="true" />
                Reset demo data
              </>
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
