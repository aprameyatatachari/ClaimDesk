import { useRef, useState } from "react"
import { CheckCircle2, FileUp, LoaderCircle, Upload } from "lucide-react"

import { api, ApiError } from "@/shared/api/client"
import type { DocumentStatus, UploadedDocument } from "@/shared/api/types"
import { Button } from "@/shared/ui/button"
import { formatDateTime, formatFileSize } from "@/shared/lib/format"

const ACCEPTED_TYPES = ["image/jpeg", "image/png", "image/webp"]

/** Document types the customer can attach as a file (photos upload separately). */
export const UPLOADABLE_DOCUMENT_TYPES = new Set([
  "RC",
  "DRIVING_LICENCE",
  "REPAIR_ESTIMATE",
  "FIR",
  "BOTH_KEYS",
])

interface DocumentUploadSectionProps {
  claimId: string
  documents: DocumentStatus[]
  missingDocuments: string[]
  uploadedDocuments: UploadedDocument[]
  maxBytes: number
  onUploaded: () => void
}

export function DocumentUploadSection({
  claimId,
  documents,
  missingDocuments,
  uploadedDocuments,
  maxBytes,
  onUploaded,
}: DocumentUploadSectionProps) {
  const labelFor = (documentType: string) =>
    documents.find((document) => document.document_type === documentType)?.label ?? documentType

  const uploadable = missingDocuments.filter((documentType) =>
    UPLOADABLE_DOCUMENT_TYPES.has(documentType),
  )

  return (
    <div className="space-y-4">
      {uploadedDocuments.length > 0 ? (
        <div className="space-y-2">
          <p className="text-xs font-medium tracking-[0.08em] text-muted-foreground uppercase">
            Uploaded files
          </p>
          <ul className="divide-y divide-border rounded-lg border border-border">
            {uploadedDocuments.map((document) => (
              <li key={document.url} className="flex items-center gap-3 px-3 py-2.5">
                <CheckCircle2 aria-hidden="true" className="size-4.5 shrink-0 text-success" />
                <a
                  href={document.url}
                  target="_blank"
                  rel="noreferrer"
                  className="min-w-0 flex-1 text-sm font-medium text-foreground underline-offset-4 hover:underline"
                >
                  {document.label}
                </a>
                <span className="hidden truncate text-xs text-muted-foreground sm:block">
                  {document.filename}
                </span>
                <span className="shrink-0 text-xs text-muted-foreground tabular-nums">
                  {formatFileSize(document.size_bytes)}
                </span>
                <span className="hidden shrink-0 text-xs text-muted-foreground md:block">
                  {formatDateTime(document.uploaded_at)}
                </span>
              </li>
            ))}
          </ul>
        </div>
      ) : null}

      {uploadable.length > 0 ? (
        <div className="space-y-2">
          <p className="text-xs font-medium tracking-[0.08em] text-muted-foreground uppercase">
            Send the missing documents
          </p>
          <p className="text-xs leading-relaxed text-muted-foreground">
            Clear photos or scans of the documents work. A JPEG, PNG or WebP file up to{" "}
            {formatFileSize(maxBytes)}.
          </p>
          <ul className="space-y-2">
            {uploadable.map((documentType) => (
              <li key={documentType}>
                <DocumentUploadRow
                  claimId={claimId}
                  documentType={documentType}
                  label={labelFor(documentType)}
                  maxBytes={maxBytes}
                  onUploaded={onUploaded}
                />
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </div>
  )
}

function DocumentUploadRow({
  claimId,
  documentType,
  label,
  maxBytes,
  onUploaded,
}: {
  claimId: string
  documentType: string
  label: string
  maxBytes: number
  onUploaded: () => void
}) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [file, setFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  function handleSelect(selected: File | null) {
    setError(null)
    if (!selected) return
    if (!ACCEPTED_TYPES.includes(selected.type)) {
      setError("Use a JPEG, PNG or WebP file.")
      return
    }
    if (selected.size > maxBytes) {
      setError(`That file is too large. The limit is ${formatFileSize(maxBytes)}.`)
      return
    }
    setFile(selected)
  }

  async function handleUpload() {
    if (!file) return
    setUploading(true)
    setError(null)
    try {
      await api.uploadDocument(claimId, documentType, file)
      setFile(null)
      if (inputRef.current) inputRef.current.value = ""
      onUploaded()
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? caught.message
          : "The document did not upload. Check your connection and try again.",
      )
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="rounded-lg border border-border px-3 py-2.5">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <span className="flex items-center gap-2 text-sm font-medium text-foreground">
          <FileUp aria-hidden="true" className="size-4 shrink-0 text-muted-foreground" />
          {label}
        </span>
        <div className="flex items-center gap-2">
          <input
            ref={inputRef}
            type="file"
            accept={ACCEPTED_TYPES.join(",")}
            className="sr-only"
            aria-label={`Upload ${label}`}
            onChange={(event) => handleSelect(event.target.files?.[0] ?? null)}
          />
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={uploading}
            onClick={() => inputRef.current?.click()}
          >
            {file ? "Change file" : "Choose file"}
          </Button>
          {file ? (
            <Button type="button" size="sm" disabled={uploading} onClick={handleUpload}>
              {uploading ? (
                <>
                  <LoaderCircle className="animate-spin" aria-hidden="true" />
                  Uploading
                </>
              ) : (
                <>
                  <Upload aria-hidden="true" />
                  Upload
                </>
              )}
            </Button>
          ) : null}
        </div>
      </div>
      {file ? (
        <p className="mt-1.5 truncate text-xs text-muted-foreground">
          {file.name} · {formatFileSize(file.size)}
        </p>
      ) : null}
      {error ? (
        <p
          className="mt-1.5 rounded-lg bg-destructive/10 px-2.5 py-1.5 text-xs leading-relaxed text-destructive"
          role="alert"
        >
          {error}
        </p>
      ) : null}
    </div>
  )
}
