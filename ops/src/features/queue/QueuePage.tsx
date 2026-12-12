import { useDeferredValue, useState } from "react"
import { ClipboardList, RotateCw, SearchX } from "lucide-react"

import { api } from "@/shared/api/client"
import { Button } from "@/shared/ui/button"
import { EmptyState } from "@/shared/components/EmptyState"
import { ErrorPanel } from "@/shared/components/ErrorPanel"
import { PageLoading } from "@/shared/components/PageLoading"
import { useAsyncData } from "@/shared/lib/use-async-data"
import { QueueCard } from "@/features/queue/QueueCard"
import { QueueFilters } from "@/features/queue/QueueFilters"
import { QueueTable } from "@/features/queue/QueueTable"

export function QueuePage() {
  const [search, setSearch] = useState("")
  const [status, setStatus] = useState("")
  const [claimType, setClaimType] = useState("")
  const [sort, setSort] = useState<"oldest" | "newest">("oldest")
  const deferredSearch = useDeferredValue(search.trim())

  const config = useAsyncData(() => api.getConfig(), [])
  const queue = useAsyncData(
    () =>
      api.getQueue({
        q: deferredSearch || undefined,
        status: status || undefined,
        claim_type: claimType || undefined,
        sort,
      }),
    [deferredSearch, status, claimType, sort],
  )

  const rows = queue.data?.items ?? []
  const hasFilters = Boolean(deferredSearch || status || claimType)

  function clearFilters() {
    setSearch("")
    setStatus("")
    setClaimType("")
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div className="space-y-1.5">
          <h1 className="text-2xl font-semibold tracking-[-0.02em]">Claims queue</h1>
          <p className="text-sm text-muted-foreground">
            Every claim in the demo, oldest submission first. Open a claim to change its status or
            answer the customer.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {queue.data ? (
            <span className="text-xs whitespace-nowrap text-muted-foreground tabular-nums">
              {queue.data.total} of{" "}
              {Object.values(queue.data.counts_by_status).reduce((sum, count) => sum + count, 0)}{" "}
              claims
            </span>
          ) : null}
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => {
              queue.reload()
              config.reload()
            }}
            disabled={queue.loading}
          >
            <RotateCw aria-hidden="true" className={queue.loading ? "animate-spin" : undefined} />
            Refresh
          </Button>
        </div>
      </div>

      {config.data ? (
        <QueueFilters
          search={search}
          onSearchChange={setSearch}
          status={status}
          onStatusChange={setStatus}
          claimType={claimType}
          onClaimTypeChange={setClaimType}
          sort={sort}
          onSortChange={setSort}
          counts={queue.data?.counts_by_status ?? {}}
          claimTypes={config.data.claim_types}
        />
      ) : null}

      {queue.error ? (
        <ErrorPanel
          title="Could not load the queue"
          message={queue.error.message}
          onRetry={queue.reload}
        />
      ) : null}

      {!queue.data && queue.loading ? <PageLoading rows={4} /> : null}

      {queue.data ? (
        rows.length === 0 ? (
          <EmptyState
            icon={
              hasFilters ? <SearchX className="size-5" /> : <ClipboardList className="size-5" />
            }
            title={hasFilters ? "No claims match these filters" : "The queue is empty"}
            description={
              hasFilters
                ? "Try a different status, claim type or search term."
                : "File a claim in the customer app to see it appear here."
            }
            action={
              hasFilters ? (
                <Button type="button" variant="outline" size="sm" onClick={clearFilters}>
                  Clear filters
                </Button>
              ) : undefined
            }
          />
        ) : (
          <>
            <div className="hidden overflow-x-auto xl:block">
              <QueueTable rows={rows} />
            </div>
            <ul className={queue.loading ? "space-y-2.5 opacity-60 xl:hidden" : "space-y-2.5 xl:hidden"}>
              {rows.map((row) => (
                <li key={row.claim_id}>
                  <QueueCard row={row} />
                </li>
              ))}
            </ul>
          </>
        )
      ) : null}

      {queue.data && queue.loading ? (
        <p className="text-center text-xs text-muted-foreground" role="status">
          Updating queue…
        </p>
      ) : null}
    </div>
  )
}
