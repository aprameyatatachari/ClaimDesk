import { Search, SlidersHorizontal } from "lucide-react"

import type { ClaimType } from "@/shared/api/types"
import { Input } from "@/shared/ui/input"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/shared/ui/select"
import { CLAIM_STATUSES } from "@/shared/lib/claim-status"
import { cn } from "@/shared/lib/utils"

interface QueueFiltersProps {
  search: string
  onSearchChange: (value: string) => void
  status: string
  onStatusChange: (value: string) => void
  claimType: string
  onClaimTypeChange: (value: string) => void
  sort: "oldest" | "newest"
  onSortChange: (value: "oldest" | "newest") => void
  counts: Record<string, number>
  claimTypes: Array<{ value: ClaimType; label: string }>
}

export function QueueFilters({
  search,
  onSearchChange,
  status,
  onStatusChange,
  claimType,
  onClaimTypeChange,
  sort,
  onSortChange,
  counts,
  claimTypes,
}: QueueFiltersProps) {
  const total = Object.values(counts).reduce((sum, count) => sum + count, 0)
  const visibleStatuses = CLAIM_STATUSES.filter((option) => (counts[option.value] ?? 0) > 0)

  return (
    <div className="space-y-3">
      <div className="flex flex-col gap-2.5 sm:flex-row sm:items-center">
        <div className="relative flex-1">
          <Search
            aria-hidden="true"
            className="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground"
          />
          <Input
            type="search"
            value={search}
            onChange={(event) => onSearchChange(event.target.value)}
            placeholder="Search claim, policy, registration or name"
            aria-label="Search claims"
            className="h-9 w-full pl-8.5"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Select
            value={claimType || "all"}
            onValueChange={(value) => onClaimTypeChange(value === "all" ? "" : value)}
          >
            <SelectTrigger className="h-9 w-full min-w-36 sm:w-auto" aria-label="Filter by claim type">
              <SlidersHorizontal aria-hidden="true" className="size-3.5 text-muted-foreground" />
              <SelectValue placeholder="Claim type" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All claim types</SelectItem>
              {claimTypes.map((type) => (
                <SelectItem key={type.value} value={type.value}>
                  {type.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          <div
            className="flex h-9 items-center rounded-lg border border-border bg-card p-0.5"
            role="group"
            aria-label="Sort order"
          >
            {(
              [
                { value: "oldest", label: "Oldest" },
                { value: "newest", label: "Newest" },
              ] as const
            ).map((option) => (
              <button
                key={option.value}
                type="button"
                aria-pressed={sort === option.value}
                onClick={() => onSortChange(option.value)}
                className={cn(
                  "h-8 rounded-md px-2.5 text-xs font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-ring",
                  sort === option.value
                    ? "bg-primary text-primary-foreground"
                    : "text-muted-foreground hover:text-foreground",
                )}
              >
                {option.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="-mx-1 flex gap-1.5 overflow-x-auto px-1 pb-1">
        <button
          type="button"
          aria-pressed={status === ""}
          onClick={() => onStatusChange("")}
          className={cn(
            "flex h-7 shrink-0 items-center gap-1.5 rounded-full border px-2.5 text-xs font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring",
            status === ""
              ? "border-primary bg-primary text-primary-foreground"
              : "border-border bg-card text-muted-foreground hover:border-primary/30 hover:text-foreground",
          )}
        >
          All claims
          <span className="tabular-nums opacity-75">{total}</span>
        </button>
        {visibleStatuses.map((option) => (
          <button
            key={option.value}
            type="button"
            aria-pressed={status === option.value}
            onClick={() => onStatusChange(option.value)}
            className={cn(
              "flex h-7 shrink-0 items-center gap-1.5 rounded-full border px-2.5 text-xs font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring",
              status === option.value
                ? "border-primary bg-primary text-primary-foreground"
                : "border-border bg-card text-muted-foreground hover:border-primary/30 hover:text-foreground",
            )}
          >
            {option.label}
            <span className="tabular-nums opacity-75">{counts[option.value] ?? 0}</span>
          </button>
        ))}
      </div>
    </div>
  )
}
