import { Camera, MessageSquare, Route, ShieldCheck, Sparkles } from "lucide-react"

import type { PublicTimelineEvent, TimelineEvent } from "@/shared/api/types"
import { formatDateTime, statusLabel } from "@/shared/lib/format"

const EVENT_TITLES: Record<string, string> = {
  CLAIM_FILED: "Claim filed",
  PHOTOS_UPLOADED: "Photos received",
  STATUS_CHANGED: "Status updated",
  ACTION_UPDATED: "Next step updated",
  MESSAGE_ADDED: "Message from the claims team",
  INTERNAL_NOTE: "Internal note",
}

function eventIcon(eventType: string) {
  switch (eventType) {
    case "CLAIM_FILED":
      return ShieldCheck
    case "PHOTOS_UPLOADED":
      return Camera
    case "STATUS_CHANGED":
      return Route
    case "MESSAGE_ADDED":
      return MessageSquare
    default:
      return Sparkles
  }
}

export function Timeline({ events }: { events: Array<TimelineEvent | PublicTimelineEvent> }) {
  const visible = events
    .filter((event) => Boolean(event.public_message) || Boolean(event.to_status))
    .slice()
    .reverse()

  if (visible.length === 0) {
    return (
      <p className="text-sm leading-relaxed text-muted-foreground">
        Updates will appear here as the claims team works on your claim.
      </p>
    )
  }

  return (
    <ol className="relative space-y-5">
      {visible.map((event, index) => {
        const Icon = eventIcon(event.event_type)
        const isLatest = index === 0
        const title =
          event.event_type === "STATUS_CHANGED" && event.to_status
            ? `Status: ${statusLabel(event.to_status)}`
            : (EVENT_TITLES[event.event_type] ?? event.event_type.replaceAll("_", " ").toLowerCase())

        return (
          <li key={event.event_id} className="relative flex gap-3.5">
            <div className="flex flex-col items-center">
              <span
                className={
                  isLatest
                    ? "flex size-8 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground"
                    : "flex size-8 shrink-0 items-center justify-center rounded-full border border-border bg-card text-muted-foreground"
                }
              >
                <Icon aria-hidden="true" className="size-4" />
              </span>
              {index < visible.length - 1 ? (
                <span className="mt-1.5 w-px flex-1 bg-border" aria-hidden="true" />
              ) : null}
            </div>
            <div className="min-w-0 flex-1 pb-1">
              <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
                <p className="text-sm font-medium text-foreground">{title}</p>
                <time
                  dateTime={event.occurred_at}
                  className="text-xs text-muted-foreground tabular-nums"
                >
                  {formatDateTime(event.occurred_at)}
                </time>
              </div>
              {event.public_message ? (
                <p className="mt-1 text-sm leading-relaxed text-muted-foreground">
                  {event.public_message}
                </p>
              ) : null}
            </div>
          </li>
        )
      })}
    </ol>
  )
}
