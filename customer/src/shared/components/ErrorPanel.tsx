import { AlertTriangle, RotateCcw } from "lucide-react"

import { Alert, AlertDescription, AlertTitle } from "@/shared/ui/alert"
import { Button } from "@/shared/ui/button"

interface ErrorPanelProps {
  title?: string
  message: string
  onRetry?: () => void
}

export function ErrorPanel({ title = "Something went wrong", message, onRetry }: ErrorPanelProps) {
  return (
    <Alert variant="destructive" className="items-start">
      <AlertTriangle className="mt-0.5 size-4" aria-hidden="true" />
      <AlertTitle>{title}</AlertTitle>
      <AlertDescription className="flex flex-col items-start gap-3">
        <span>{message}</span>
        {onRetry ? (
          <Button type="button" variant="outline" size="sm" onClick={onRetry}>
            <RotateCcw aria-hidden="true" />
            Try again
          </Button>
        ) : null}
      </AlertDescription>
    </Alert>
  )
}
