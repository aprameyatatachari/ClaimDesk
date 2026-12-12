import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react"

import { api, ApiError } from "@/shared/api/client"
import type { Policy } from "@/shared/api/types"
import { SessionContext } from "@/features/session/session-context"

interface SessionLookup {
  policy: Policy | null
  error: string | null
}

async function readSession(): Promise<SessionLookup> {
  try {
    const session = await api.getSession()
    return { policy: session.policy, error: null }
  } catch (caught) {
    if (caught instanceof ApiError && caught.status === 401) {
      return { policy: null, error: null }
    }
    return {
      policy: null,
      error: caught instanceof Error ? caught.message : "Unable to restore your session.",
    }
  }
}

export function SessionProvider({ children }: { children: ReactNode }) {
  const [policy, setPolicy] = useState<Policy | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    readSession().then((lookup) => {
      if (!active) return
      setPolicy(lookup.policy)
      setError(lookup.error)
      setLoading(false)
    })
    return () => {
      active = false
    }
  }, [])

  const refresh = useCallback(async () => {
    const lookup = await readSession()
    setPolicy(lookup.policy)
    setError(lookup.error)
    setLoading(false)
  }, [])

  const signIn = useCallback((nextPolicy: Policy) => {
    setPolicy(nextPolicy)
    setError(null)
  }, [])

  const signOut = useCallback(async () => {
    try {
      await api.logout()
    } finally {
      setPolicy(null)
    }
  }, [])

  const value = useMemo(
    () => ({ policy, loading, error, signIn, signOut, refresh }),
    [policy, loading, error, signIn, signOut, refresh],
  )

  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>
}
