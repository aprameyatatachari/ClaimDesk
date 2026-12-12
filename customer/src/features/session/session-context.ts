import { createContext } from "react"

import type { Policy } from "@/shared/api/types"

export interface SessionValue {
  policy: Policy | null
  loading: boolean
  error: string | null
  signIn: (policy: Policy) => void
  signOut: () => Promise<void>
  refresh: () => Promise<void>
}

export const SessionContext = createContext<SessionValue | null>(null)
