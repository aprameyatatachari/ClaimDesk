import { CheckCircle2, CircleAlert } from "lucide-react"

import { Checkbox } from "@/shared/ui/checkbox"
import { Label } from "@/shared/ui/label"
import type { DocumentType } from "@/shared/api/types"

interface DocumentChecklistProps {
  required: string[]
  documentTypes: Array<{ value: string; label: string }>
  selected: DocumentType[]
  onChange: (selected: DocumentType[]) => void
}

export function DocumentChecklist({
  required,
  documentTypes,
  selected,
  onChange,
}: DocumentChecklistProps) {
  const items = required.filter((document) => document !== "PHOTOS")

  function toggle(documentType: DocumentType, checked: boolean) {
    onChange(
      checked
        ? [...selected.filter((item) => item !== documentType), documentType]
        : selected.filter((item) => item !== documentType),
    )
  }

  return (
    <div className="space-y-3">
      <p className="text-sm leading-relaxed text-muted-foreground">
        Tick the documents you can share now. The claims team will ask for anything missing, so you
        do not need to wait to file.
      </p>
      <ul className="divide-y divide-border overflow-hidden rounded-lg border border-border bg-card">
        {items.map((documentType) => {
          const label =
            documentTypes.find((item) => item.value === documentType)?.label ?? documentType
          const checked = selected.includes(documentType as DocumentType)
          return (
            <li key={documentType}>
              <Label
                htmlFor={`document-${documentType}`}
                className="flex cursor-pointer items-center gap-3 px-4 py-3 text-sm font-normal hover:bg-muted/50"
              >
                <Checkbox
                  id={`document-${documentType}`}
                  checked={checked}
                  onCheckedChange={(value) =>
                    toggle(documentType as DocumentType, value === true)
                  }
                />
                <span className="flex-1">{label}</span>
                {checked ? (
                  <CheckCircle2 aria-hidden="true" className="size-4 text-success" />
                ) : (
                  <CircleAlert aria-hidden="true" className="size-4 text-warning" />
                )}
              </Label>
            </li>
          )
        })}
      </ul>
      <p className="text-xs leading-relaxed text-muted-foreground">
        Damage photos are added in the photo section below and are not ticked here.
      </p>
    </div>
  )
}
