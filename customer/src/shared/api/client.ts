import type {
  ClaimCreateRequest,
  ClaimDetail,
  ClaimStatusLookup,
  ClaimSummary,
  ClaimUpdateRequest,
  DocumentUploadResult,
  FiledClaim,
  Garage,
  OpsClaimDetail,
  OpsQueueResponse,
  PhotoUploadResult,
  Policy,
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
    throw new ApiError(0, "Cannot reach the ClaimDesk service. Check your connection and try again.")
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
  lookupPolicy(policyNo: string, registration: string) {
    return request<{ policy: Policy }>(
      "/api/customer/policy-lookup",
      jsonBody({ policy_no: policyNo, registration }),
    )
  },

  getSession() {
    return request<{ policy: Policy }>("/api/customer/session")
  },

  logout() {
    return request<void>("/api/customer/logout", { method: "POST" })
  },

  getConfig() {
    return request<PublicConfig>("/api/config")
  },

  getGarages() {
    return request<Garage[]>("/api/garages")
  },

  createClaim(payload: ClaimCreateRequest) {
    return request<FiledClaim>("/api/claims", jsonBody(payload))
  },

  getClaims() {
    return request<ClaimSummary[]>("/api/customer/claims")
  },

  getClaim(claimId: string) {
    return request<ClaimDetail>(`/api/customer/claims/${encodeURIComponent(claimId)}`)
  },

  getClaimStatus(claimId: string) {
    return request<ClaimStatusLookup>(`/api/claims/${encodeURIComponent(claimId)}/status`)
  },

  uploadPhotos(claimId: string, files: File[]) {
    const body = new FormData()
    for (const file of files) body.append("files", file)
    return request<PhotoUploadResult>(
      `/api/customer/claims/${encodeURIComponent(claimId)}/photos`,
      { method: "POST", body },
    )
  },

  uploadDocument(claimId: string, documentType: string, file: File) {
    const body = new FormData()
    body.append("document_type", documentType)
    body.append("file", file)
    return request<DocumentUploadResult>(
      `/api/customer/claims/${encodeURIComponent(claimId)}/documents`,
      { method: "POST", body },
    )
  },

  recordDecision(claimId: string, decision: "proceed" | "withdraw") {
    return request<ClaimDetail>(
      `/api/customer/claims/${encodeURIComponent(claimId)}/decision`,
      jsonBody({ decision }),
    )
  },

  getOpsQueue(filters: QueueFilters) {
    const params = new URLSearchParams()
    if (filters.q) params.set("q", filters.q)
    if (filters.status) params.set("status", filters.status)
    if (filters.claim_type) params.set("claim_type", filters.claim_type)
    if (filters.sort) params.set("sort", filters.sort)
    const query = params.toString()
    return request<OpsQueueResponse>(`/api/ops/claims${query ? `?${query}` : ""}`)
  },

  getOpsClaim(claimId: string) {
    return request<OpsClaimDetail>(`/api/ops/claims/${encodeURIComponent(claimId)}`)
  },

  updateClaim(claimId: string, payload: ClaimUpdateRequest) {
    return request<OpsClaimDetail>(
      `/api/ops/claims/${encodeURIComponent(claimId)}`,
      { ...jsonBody(payload), method: "PATCH" },
    )
  },

  resetDemo() {
    return request<{ ok: boolean }>("/api/admin/reset", jsonBody({}))
  },
}
