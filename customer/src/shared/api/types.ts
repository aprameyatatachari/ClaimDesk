export type ClaimType = "accident" | "theft" | "flood" | "glass"

export type PartType = "plastic" | "rubber" | "fibreglass" | "glass" | "paint" | "labour" | "metal"

export type DocumentType =
  | "RC"
  | "DRIVING_LICENCE"
  | "REPAIR_ESTIMATE"
  | "PHOTOS"
  | "FIR"
  | "BOTH_KEYS"

export type ClaimStatus =
  | "MANUAL_REVIEW"
  | "DOCS_PENDING"
  | "SENIOR_REVIEW"
  | "CUSTOMER_CONFIRMATION_PENDING"
  | "FAST_TRACK_APPROVED"
  | "APPROVED"
  | "SETTLED"
  | "REJECTED"
  | "REJECT_RECOMMENDED"
  | "AUTO_CLOSED"

export type NextActionOwner = "customer" | "ops"

export interface NextAction {
  owner: NextActionOwner | null
  type: string | null
  text: string | null
}

export interface Garage {
  garage_id: string
  name: string
  city: string
  network: boolean
}

export interface Policy {
  policy_no: string
  holder_first_name: string
  city: string
  make_model: string
  reg_no: string
  first_registration_date: string
  idv_inr: number
  start_date: string
  end_date: string
  zero_dep_addon: boolean
  ncb_percent: number
}

export interface EstimateLine {
  item: string
  part_type: string
  part_type_label: string
  amount_inr: number
}

export interface DocumentStatus {
  document_type: string
  label: string
  source: "declared" | "derived" | ""
  submitted: boolean
  required: boolean
}

export interface Photo {
  photo_id: string
  filename: string
  media_type: string
  size_bytes: number
  uploaded_at: string
  url: string
}

export interface UploadedDocument {
  document_type: string
  label: string
  filename: string
  media_type: string
  size_bytes: number
  uploaded_at: string
  url: string
}

export interface TimelineEvent {
  event_id: number
  occurred_at: string
  actor: "customer" | "ops" | "system" | string
  event_type: string
  from_status: ClaimStatus | null
  to_status: ClaimStatus | null
  public_message: string | null
  internal_note: string | null
}

export interface ClaimSummary {
  claim_id: string
  claim_type: ClaimType
  claim_type_label: string
  incident_date: string
  status: ClaimStatus
  status_label: string
  next_action: NextAction
  garage: Garage | null
  created_at: string
  updated_at: string
  photo_count: number
  garage_repair_estimate_inr: number
}

export interface ClaimDetail extends ClaimSummary {
  description: string
  policy: Policy
  documents: DocumentStatus[]
  missing_documents: string[]
  estimate_lines: EstimateLine[]
  estimated_payable_inr: number | null
  ncb_at_stake_inr: number | null
  decision_reason: string | null
  ncb_decision: "proceed" | "withdraw" | null
  uploaded_documents: UploadedDocument[]
  photos: Photo[]
  timeline: TimelineEvent[]
}

export interface FiledClaim {
  claim_id: string
  status: ClaimStatus
  status_label: string
  next_action: NextAction
  policy_no: string
  garage: Garage | null
  created_at: string
}

export interface PhotoUploadResult {
  claim_id: string
  status: ClaimStatus
  status_label: string
  next_action: NextAction
  photos: Photo[]
}

export interface DocumentUploadResult {
  claim_id: string
  document_type: string
  file_id: string
  status: ClaimStatus
  status_label: string
  next_action: NextAction
  missing_documents: string[]
  uploaded_documents: UploadedDocument[]
}

export interface ClaimCreateRequest {
  policy_no?: string | null
  garage_id?: string | null
  claim_type: ClaimType
  incident_date: string
  description: string
  reported_at?: string | null
  declarations: {
    driver_had_valid_licence: boolean
    alcohol_involved: boolean
    commercial_use: boolean
    cause: string | null
  }
  documents_submitted: string[]
  estimate: Array<{
    item: string
    part_type: string
    amount_inr: number
  }>
}

export interface OpsQueueRow {
  claim_id: string
  policy_no: string
  holder_first_name: string
  make_model: string
  reg_no: string
  claim_type: ClaimType
  claim_type_label: string
  status: ClaimStatus
  status_label: string
  next_action: NextAction
  garage_name: string | null
  submitted_at: string
  photo_count: number
  garage_repair_estimate_inr: number
}

export interface OpsQueueResponse {
  items: OpsQueueRow[]
  total: number
  counts_by_status: Record<string, number>
}

export interface OpsClaimDetail {
  claim_id: string
  policy: Policy
  garage: Garage | null
  claim_type: ClaimType
  claim_type_label: string
  incident_date: string
  reported_at: string
  description: string
  status: ClaimStatus
  status_label: string
  status_updated_at: string
  next_action: NextAction
  declarations: {
    driver_had_valid_licence: boolean
    alcohol_involved: boolean
    commercial_use: boolean
    cause: string | null
  }
  documents: DocumentStatus[]
  estimate_lines: EstimateLine[]
  garage_repair_estimate_inr: number
  approved_amount_inr: number | null
  photos: Photo[]
  timeline: TimelineEvent[]
  created_at: string
  updated_at: string
}

export interface ClaimUpdateRequest {
  status?: ClaimStatus
  next_action_owner?: NextActionOwner | null
  next_action_type?: string | null
  next_action_text?: string | null
  public_message?: string | null
  internal_note?: string | null
}

export interface PublicConfig {
  demo_mode: boolean
  demo_today: string
  claim_types: Array<{
    value: ClaimType
    label: string
    required_documents: string[]
  }>
  document_types: Array<{ value: string; label: string }>
  part_types: Array<{ value: string; label: string }>
  next_action_types: Array<{ value: string; label: string }>
  max_upload_bytes: number
  max_photos_per_claim: number
}

export interface PublicTimelineEvent {
  event_id: number
  occurred_at: string
  actor: "customer" | "ops" | "system" | string
  event_type: string
  from_status: ClaimStatus | null
  to_status: ClaimStatus | null
  public_message: string | null
}

export interface ClaimStatusLookup {
  claim_id: string
  claim_type: ClaimType
  claim_type_label: string
  status: ClaimStatus
  status_label: string
  status_updated_at: string
  next_action: NextAction
  timeline: PublicTimelineEvent[]
  created_at: string
  updated_at: string
}

export interface QueueFilters {
  q?: string
  status?: string
  claim_type?: string
  sort?: "oldest" | "newest"
}
