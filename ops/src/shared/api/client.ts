import type {
  ClaimUpdateRequest,
  OpsClaimDetail,
  OpsQueueResponse,
  PublicConfig,
  QueueFilters,
} from "./types"

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = "ApiError"
    this.status = status
  }
}

function detailMessage(payload: unknown, fallback: string): string {
  if (!payload || typeof payload !== "object") return fallback
  const detail = (payload as { detail?: unknown }).detail
  if (typeof detail === "string") return detail
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => {
        if (!item || typeof item !== "object") return null
        const record = item as { msg?: unknown; loc?: unknown }
        const location = Array.isArray(record.loc) ? record.loc.slice(1).join(".") : ""
        const message = typeof record.msg === "string" ? record.msg : ""
        if (!message) return null
        return location ? `${location}: ${message}` : message
      })
      .filter(Boolean)
    if (messages.length > 0) return messages.join("; ")
  }
  return fallback
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response
  try {
    response = await fetch(path, { credentials: "include", ...init })
  } catch {
    throw new ApiError(0, "Cannot reach the ClaimDesk service. Check the API is running.")
  }

  if (!response.ok) {
    let payload: unknown = null
    try {
      payload = await response.json()
    } catch {
      payload = null
    }
    throw new ApiError(response.status, detailMessage(payload, "Something went wrong. Try again."))
  }

  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

function jsonBody(body: unknown): RequestInit {
  return {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  }
}

export const api = {
  getConfig() {
    return request<PublicConfig>("/api/config")
  },

  getQueue(filters: QueueFilters) {
    const params = new URLSearchParams()
    if (filters.q) params.set("q", filters.q)
    if (filters.status) params.set("status", filters.status)
    if (filters.claim_type) params.set("claim_type", filters.claim_type)
    if (filters.sort) params.set("sort", filters.sort)
    const query = params.toString()
    return request<OpsQueueResponse>(`/api/ops/claims${query ? `?${query}` : ""}`)
  },

  getClaim(claimId: string) {
    return request<OpsClaimDetail>(`/api/ops/claims/${encodeURIComponent(claimId)}`)
  },

  updateClaim(claimId: string, payload: ClaimUpdateRequest) {
    return request<OpsClaimDetail>(`/api/ops/claims/${encodeURIComponent(claimId)}`, {
      ...jsonBody(payload),
      method: "PATCH",
    })
  },

  resetDemo() {
    return request<{ ok: boolean }>("/api/admin/reset", jsonBody({}))
  },
}
