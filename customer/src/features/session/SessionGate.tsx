import { Navigate, useLocation } from "react-router-dom"
import type { ReactNode } from "react"

import { PageLoading } from "@/shared/components/PageLoading"
import { useSession } from "@/features/session/use-session"

export function SessionGate({ children }: { children: ReactNode }) {
  const { policy, loading } = useSession()
  const location = useLocation()

  if (loading) return <PageLoading />
  if (!policy) {
    return <Navigate to="/" replace state={{ from: location.pathname }} />
  }
  return children
}
