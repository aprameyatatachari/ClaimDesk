import { Link, NavLink, Outlet, useNavigate } from "react-router-dom"
import { LogOut } from "lucide-react"

import { Brand } from "@/shared/components/Brand"
import { Button } from "@/shared/ui/button"
import { useSession } from "@/features/session/use-session"

export function AppShell() {
  const { policy, signOut } = useSession()
  const navigate = useNavigate()

  async function handleSignOut() {
    await signOut()
    navigate("/")
  }

  return (
    <div className="min-h-dvh bg-background">
      <header className="sticky top-0 z-30 border-b border-border/80 bg-background/90 backdrop-blur-sm">
        <div className="mx-auto flex h-16 w-full max-w-5xl items-center justify-between gap-4 px-4 sm:px-6">
          <Link to="/" className="rounded-md focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ring">
            <Brand />
          </Link>
          <div className="flex items-center gap-2">
            {policy ? (
              <>
                <NavLink
                  to="/claims"
                  className={({ isActive }) =>
                    `rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
                      isActive ? "bg-accent text-accent-foreground" : "text-muted-foreground hover:text-foreground"
                    }`
                  }
                >
                  Your claims
                </NavLink>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={handleSignOut}
                  className="text-muted-foreground"
                >
                  <LogOut aria-hidden="true" />
                  <span className="hidden sm:inline">Switch policy</span>
                </Button>
              </>
            ) : (
              <span className="hidden text-xs text-muted-foreground sm:block">
                SureDrive motor insurance
              </span>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-5xl px-4 py-8 sm:px-6 sm:py-12">
        <Outlet />
      </main>

      <footer className="mx-auto w-full max-w-5xl px-4 pb-8 sm:px-6">
        <div className="flex flex-col gap-1 border-t border-border pt-5 text-xs leading-relaxed text-muted-foreground sm:flex-row sm:items-center sm:justify-between">
          <span>ClaimDesk demo for SureDrive motor claims.</span>
          <span>Synthetic policies, vehicles and claims. Local demo data.</span>
        </div>
      </footer>
    </div>
  )
}
