import { useEffect, useId, useRef, useState, type ChangeEvent } from "react"
import { Camera, ImagePlus, X } from "lucide-react"

import { Button } from "@/shared/ui/button"
import { cn } from "@/shared/lib/utils"
import { formatFileSize } from "@/shared/lib/format"

const ACCEPTED_TYPES = ["image/jpeg", "image/png", "image/webp"]

interface PhotoPickerProps {
  files: File[]
  onChange: (files: File[]) => void
  remaining: number
  maxBytes: number
  disabled?: boolean
  hint?: string
  variant?: "blank" | "compact"
}

function validateFiles(incoming: File[], remaining: number, maxBytes: number): string | null {
  if (incoming.length > remaining) {
    return remaining === 0
      ? "This claim already has the maximum number of photos."
      : `You can add ${remaining} more ${remaining === 1 ? "photo" : "photos"}.`
  }
  for (const file of incoming) {
    if (!ACCEPTED_TYPES.includes(file.type)) {
      return "Use a JPEG, PNG or WebP photo."
    }
    if (file.size > maxBytes) {
      return `Each photo must be ${formatFileSize(maxBytes)} or smaller. This one is ${formatFileSize(file.size)}.`
    }
  }
  return null
}

export function PhotoPicker({
  files,
  onChange,
  remaining,
  maxBytes,
  disabled = false,
  hint,
  variant = "blank",
}: PhotoPickerProps) {
  const inputId = useId()
  const inputRef = useRef<HTMLInputElement>(null)
  const [error, setError] = useState<string | null>(null)
  const [previews, setPreviews] = useState<string[]>([])
  const slotsLeft = Math.max(0, remaining - files.length)

  useEffect(() => {
    const urls = files.map((file) => URL.createObjectURL(file))
    // oxlint-disable-next-line react/set-state-in-effect -- object URLs are an external resource created and revoked with the files.
    setPreviews(urls)
    return () => urls.forEach((url) => URL.revokeObjectURL(url))
  }, [files])

  function handleSelection(event: ChangeEvent<HTMLInputElement>) {
    const incoming = Array.from(event.target.files ?? [])
    event.target.value = ""
    if (incoming.length === 0) return
    const problem = validateFiles(incoming, slotsLeft, maxBytes)
    if (problem) {
      setError(problem)
      return
    }
    setError(null)
    onChange([...files, ...incoming])
  }

  function removeFile(index: number) {
    setError(null)
    onChange(files.filter((_, position) => position !== index))
  }

  return (
    <div className="space-y-3">
      <input
        ref={inputRef}
        id={inputId}
        type="file"
        accept={ACCEPTED_TYPES.join(",")}
        multiple
        className="sr-only"
        onChange={handleSelection}
        disabled={disabled || slotsLeft === 0}
      />

      {files.length > 0 ? (
        <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          {files.map((file, index) => (
            <li
              key={`${file.name}-${file.lastModified}-${index}`}
              className="group relative overflow-hidden rounded-lg border border-border bg-muted"
            >
              {previews[index] ? (
                <img
                  src={previews[index]}
                  alt={`Selected photo ${index + 1}: ${file.name}`}
                  className="aspect-4/3 w-full object-cover"
                />
              ) : null}
              <div className="flex items-center justify-between gap-2 px-2 py-1.5">
                <span className="truncate text-xs text-muted-foreground">{file.name}</span>
                <span className="shrink-0 text-[0.7rem] text-muted-foreground tabular-nums">
                  {formatFileSize(file.size)}
                </span>
              </div>
              <button
                type="button"
                onClick={() => removeFile(index)}
                className="absolute top-1.5 right-1.5 flex size-6 items-center justify-center rounded-full bg-background/90 text-foreground shadow-sm ring-1 ring-border transition-colors hover:bg-background"
                aria-label={`Remove ${file.name}`}
                disabled={disabled}
              >
                <X aria-hidden="true" className="size-3.5" />
              </button>
            </li>
          ))}
        </ul>
      ) : null}

      <button
        type="button"
        onClick={() => inputRef.current?.click()}
        disabled={disabled || slotsLeft === 0}
        className={cn(
          "flex w-full items-center justify-center gap-3 rounded-xl border border-dashed px-4 text-left transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring disabled:cursor-not-allowed disabled:opacity-60",
          variant === "blank" ? "flex-col py-8 text-center" : "py-3.5",
          "border-border bg-muted/30 hover:border-primary/40 hover:bg-accent/40",
        )}
        aria-describedby={`${inputId}-hint`}
      >
        <span className="flex size-10 items-center justify-center rounded-full bg-card text-primary ring-1 ring-border">
          {variant === "blank" ? (
            <Camera aria-hidden="true" className="size-5" />
          ) : (
            <ImagePlus aria-hidden="true" className="size-4.5" />
          )}
        </span>
        <span className={variant === "blank" ? "space-y-1" : "space-y-0.5"}>
          <span className="block text-sm font-medium text-foreground">
            {remaining === 0 ? "Photo limit reached" : "Add damage photos"}
          </span>
          <span id={`${inputId}-hint`} className="block text-xs leading-relaxed text-muted-foreground">
            {hint ?? "JPEG, PNG or WebP. Up to 5 MB each."}
          </span>
        </span>
      </button>

      {error ? (
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
      ) : null}

      {files.length > 0 ? (
        <div className="flex items-center justify-between gap-3">
          <p className="text-xs text-muted-foreground">
            {files.length} {files.length === 1 ? "photo" : "photos"} selected
            {remaining - files.length > 0 ? ` · ${remaining - files.length} more allowed` : ""}
          </p>
          <Button
            type="button"
            variant="ghost"
            size="xs"
            onClick={() => {
              setError(null)
              onChange([])
            }}
            disabled={disabled}
          >
            Clear all
          </Button>
        </div>
      ) : null}
    </div>
  )
}
