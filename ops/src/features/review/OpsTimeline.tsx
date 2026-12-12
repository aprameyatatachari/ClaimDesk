import { Camera, Lock, MessageSquare, Route, ShieldCheck, Sparkles } from "lucide-react"

import type { TimelineEvent } from "@/shared/api/types"
import { formatDateTime, statusLabel } from "@/shared/lib/format"

const EVENT_TITLES: Record<string, string> = {
  CLAIM_FILED: "Claim filed",
  PHOTOS_UPLOADED: "Photos uploaded",
  STATUS_CHANGED: "Status changed",
  ACTION_UPDATED: "Next action changed",
  MESSAGE_ADDED: "Public message added",
  INTERNAL_NOTE: "Internal note",
}

function EventIcon({ eventType }: { eventType: string }) {
  const Icon =
    eventType === "CLAIM_FILED"
      ? ShieldCheck
      : eventType === "PHOTOS_UPLOADED"
        ? Camera
        : eventType === "STATUS_CHANGED"
          ? Route
          : eventType === "MESSAGE_ADDED"
            ? MessageSquare
            : Sparkles
  return <Icon aria-hidden="true" className="size-4" />
}

export function OpsTimeline({ events }: { events: TimelineEvent[] }) {
  if (events.length === 0) {
    return <p className="text-sm text-muted-foreground">No audit events recorded yet.</p>
  }

  const ordered = events.slice().reverse()

  return (
    <ol className="space-y-4">
      {ordered.map((event, index) => (
        <li key={event.event_id} className="relative flex gap-3">
          <div className="flex flex-col items-center">
            <span
              className={
                index === 0
                  ? "flex size-8 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground"
                  : "flex size-8 shrink-0 items-center justify-center rounded-full border border-border bg-card text-muted-foreground"
              }
            >
              <EventIcon eventType={event.event_type} />
            </span>
            {index < ordered.length - 1 ? (
              <span className="mt-1.5 w-px flex-1 bg-border" aria-hidden="true" />
            ) : null}
          </div>
          <div className="min-w-0 flex-1 pb-1">
            <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
              <p className="text-sm font-medium text-foreground">
                {event.event_type === "STATUS_CHANGED" && event.to_status
                  ? event.from_status
                    ? `${statusLabel(event.from_status)} → ${statusLabel(event.to_status)}`
                    : `Status: ${statusLabel(event.to_status)}`
                  : (EVENT_TITLES[event.event_type] ??
                    event.event_type.replaceAll("_", " ").toLowerCase())}
              </p>
              <time
                dateTime={event.occurred_at}
                className="text-xs text-muted-foreground tabular-nums"
              >
                {formatDateTime(event.occurred_at)} · {event.actor}
              </time>
            </div>
            {event.public_message ? (
              <p className="mt-1 text-sm leading-relaxed text-muted-foreground">
                {event.public_message}
              </p>
            ) : null}
            {event.internal_note ? (
              <p className="mt-1.5 flex items-start gap-1.5 rounded-md bg-warning-soft px-2.5 py-1.5 text-xs leading-relaxed text-warning">
                <Lock aria-hidden="true" className="mt-0.5 size-3.5 shrink-0" />
                <span>
                  <span className="font-medium">Internal only: </span>
                  {event.internal_note}
                </span>
              </p>
            ) : null}
          </div>
        </li>
      ))}
    </ol>
  )
}
