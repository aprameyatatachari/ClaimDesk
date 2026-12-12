import { Plus, Trash2 } from "lucide-react"

import { Button } from "@/shared/ui/button"
import { Input } from "@/shared/ui/input"
import { Label } from "@/shared/ui/label"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/shared/ui/select"
import { formatInr } from "@/shared/lib/format"
import {
  MAX_ESTIMATE_LINES,
  estimateTotalInr,
  newEstimateLine,
  type EstimateDraftLine,
} from "@/features/filing/claim-form"

interface EstimateLinesEditorProps {
  lines: EstimateDraftLine[]
  partTypes: Array<{ value: string; label: string }>
  onChange: (lines: EstimateDraftLine[]) => void
  error?: string
}

export function EstimateLinesEditor({ lines, partTypes, onChange, error }: EstimateLinesEditorProps) {
  function updateLine(id: string, patch: Partial<EstimateDraftLine>) {
    onChange(lines.map((line) => (line.id === id ? { ...line, ...patch } : line)))
  }

  function removeLine(id: string) {
    onChange(lines.filter((line) => line.id !== id))
  }

  function addLine() {
    if (lines.length >= MAX_ESTIMATE_LINES) return
    onChange([...lines, newEstimateLine()])
  }

  return (
    <div className="space-y-4">
      {lines.length === 0 ? (
        <div className="rounded-lg border border-dashed border-border px-4 py-6 text-center">
          <p className="text-sm text-muted-foreground">
            Add each repair item the garage quoted. You can leave this empty if the garage has not
            shared an estimate yet.
          </p>
        </div>
      ) : null}

      <ul className="space-y-3">
        {lines.map((line, index) => (
          <li key={line.id} className="rounded-lg border border-border bg-card p-3 sm:p-4">
            <div className="grid gap-3 sm:grid-cols-[1fr_9.5rem_8.5rem_auto] sm:items-end">
              <div className="space-y-1.5">
                <Label htmlFor={`estimate-item-${line.id}`} className="text-xs">
                  Item {index + 1}
                </Label>
                <Input
                  id={`estimate-item-${line.id}`}
                  value={line.item}
                  onChange={(event) => updateLine(line.id, { item: event.target.value })}
                  placeholder="Rear bumper"
                  maxLength={120}
                  className="h-9"
                />
              </div>

              <div className="space-y-1.5">
                <Label htmlFor={`estimate-part-${line.id}`} className="text-xs">
                  Part type
                </Label>
                <Select
                  value={line.partType}
                  onValueChange={(value) =>
                    updateLine(line.id, { partType: value as EstimateDraftLine["partType"] })
                  }
                >
                  <SelectTrigger id={`estimate-part-${line.id}`} className="h-9 w-full">
                    <SelectValue placeholder="Part type" />
                  </SelectTrigger>
                  <SelectContent>
                    {partTypes.map((partType) => (
                      <SelectItem key={partType.value} value={partType.value}>
                        {partType.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor={`estimate-amount-${line.id}`} className="text-xs">
                  Amount (₹)
                </Label>
                <Input
                  id={`estimate-amount-${line.id}`}
                  inputMode="numeric"
                  value={line.amount}
                  onChange={(event) =>
                    updateLine(line.id, { amount: event.target.value.replace(/[^\d]/g, "") })
                  }
                  placeholder="8500"
                  className="h-9 tabular-nums"
                />
              </div>

              <Button
                type="button"
                variant="ghost"
                size="icon-sm"
                onClick={() => removeLine(line.id)}
                className="text-muted-foreground hover:text-destructive"
                aria-label={`Remove estimate line ${index + 1}`}
              >
                <Trash2 aria-hidden="true" />
              </Button>
            </div>
          </li>
        ))}
      </ul>

      {error ? <p className="text-sm text-destructive">{error}</p> : null}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={addLine}
          disabled={lines.length >= MAX_ESTIMATE_LINES}
        >
          <Plus aria-hidden="true" />
          Add estimate line
        </Button>
        <p className="text-sm text-muted-foreground">
          Gross total{" "}
          <span className="font-semibold text-foreground tabular-nums">
            {formatInr(estimateTotalInr(lines))}
          </span>
        </p>
      </div>
    </div>
  )
}
