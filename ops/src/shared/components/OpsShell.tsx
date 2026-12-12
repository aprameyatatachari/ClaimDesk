import { Link, NavLink, Outlet } from "react-router-dom"
import { CalendarClock, ClipboardList, ShieldQuestion } from "lucide-react"

import { api } from "@/shared/api/client"
import { Brand } from "@/shared/components/Brand"
import { DemoResetButton } from "@/shared/components/DemoResetButton"
import { useAsyncData } from "@/shared/lib/use-async-data"
import { formatDate } from "@/shared/lib/format"
import { cn } from "@/shared/lib/utils"

export function OpsShell() {
  const config = useAsyncData(() => api.getConfig(), [])
  const demoMode = config.data?.demo_mode ?? false

  return (
    <div className="min-h-dvh bg-background lg:grid lg:grid-cols-[15.5rem_minmax(0,1fr)]">
      <aside className="sticky top-0 hidden h-dvh flex-col border-r border-sidebar-border bg-sidebar text-sidebar-foreground lg:flex">
        <div className="px-5 py-5">
          <Link
            to="/"
            className="rounded-md focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-sidebar-ring"
          >
            <Brand />
          </Link>
          <p className="mt-5 text-[0.68rem] font-medium tracking-[0.12em] text-muted-foreground uppercase">
            Claims operations
          </p>
          <nav className="mt-2.5">
            <NavLink
              to="/"
              end
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                  isActive
                    ? "bg-sidebar-accent text-sidebar-accent-foreground"
                    : "text-sidebar-foreground/75 hover:bg-sidebar-accent/60 hover:text-sidebar-foreground",
                )
              }
            >
              <ClipboardList aria-hidden="true" className="size-4" />
              Claims queue
            </NavLink>
          </nav>
        </div>

        <div className="mt-auto space-y-3 border-t border-sidebar-border px-4 py-4">
          {demoMode ? (
            <div className="rounded-lg border border-sidebar-border bg-background/60 px-3 py-2.5">
              <p className="flex items-center gap-1.5 text-[0.68rem] font-medium tracking-[0.1em] text-muted-foreground uppercase">
                <CalendarClock aria-hidden="true" className="size-3.5" />
                Demo workspace
              </p>
              <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                Seed data is fixed to{" "}
                <span className="font-medium text-foreground">
                  {config.data ? formatDate(config.data.demo_today) : "today"}
                </span>
                .
              </p>
              <div className="mt-2.5">
                <DemoResetButton />
              </div>
            </div>
          ) : null}
          <p className="px-1 text-[0.68rem] leading-relaxed text-muted-foreground">
            Internal tool · Level 1 demo
          </p>
        </div>
      </aside>

      <div className="flex min-h-dvh flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between gap-3 border-b border-border bg-background/90 px-4 backdrop-blur-sm lg:hidden">
          <Link to="/" className="rounded-md focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ring">
            <Brand />
          </Link>
          <div className="flex items-center gap-2">
            {demoMode ? <DemoResetButton compact /> : null}
          </div>
        </header>

        <main className="flex-1 px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
          <div className="mx-auto w-full max-w-7xl">
            <Outlet />
          </div>
        </main>

        <footer className="border-t border-border px-4 py-4 sm:px-6 lg:px-8">
          <p className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-2 gap-y-1 text-xs text-muted-foreground">
            <ShieldQuestion aria-hidden="true" className="size-3.5" />
            Internal notes are never shown to customers. Every status change is audited.
          </p>
        </footer>
      </div>
    </div>
  )
}
