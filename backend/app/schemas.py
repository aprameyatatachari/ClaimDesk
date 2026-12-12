"""Request and response models for the ClaimDesk API."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domain import CLAIM_TYPES, DOCUMENT_TYPES, PART_TYPES, STATUSES

ClaimType = Literal["accident", "theft", "flood", "glass"]
PartType = Literal[
    "plastic",
    "rubber",
    "fibreglass",
    "glass",
    "paint",
    "labour",
    "metal",
    "total",
]
DocumentType = Literal["RC", "DRIVING_LICENCE", "REPAIR_ESTIMATE", "PHOTOS", "FIR", "BOTH_KEYS"]
ClaimStatus = Literal[
    "MANUAL_REVIEW",
    "DOCS_PENDING",
    "SENIOR_REVIEW",
    "CUSTOMER_CONFIRMATION_PENDING",
    "FAST_TRACK_APPROVED",
    "APPROVED",
    "SETTLED",
    "REJECTED",
    "REJECT_RECOMMENDED",
    "AUTO_CLOSED",
]
NextActionOwner = Literal["customer", "ops"]


class PolicyLookupRequest(BaseModel):
    """Policy number plus registration, both required together."""

    model_config = ConfigDict(extra="ignore")

    policy_no: str = Field(min_length=3, max_length=32)
    registration: str = Field(min_length=3, max_length=32)


class DeclarationsIn(BaseModel):
    """Statements the customer makes while filing."""

    model_config = ConfigDict(extra="ignore")

    driver_had_valid_licence: bool = True
    alcohol_involved: bool = False
    commercial_use: bool = False
    cause: str | None = Field(default=None, max_length=120)


class EstimateLineIn(BaseModel):
    """One garage estimate line, supplied in whole rupees."""

    model_config = ConfigDict(extra="ignore")

    item: str = Field(min_length=1, max_length=120)
    part_type: PartType
    amount_inr: int = Field(ge=0, le=10_000_000)


class ClaimCreate(BaseModel):
    """A claim submission from the customer app or the official contract.

    The customer app relies on its verified session; callers without a session
    must send ``policy_no``. ``claim_id`` is optional and preserved when sent.
    """

    model_config = ConfigDict(extra="ignore")

    claim_id: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_-]{3,32}$")
    policy_no: str | None = Field(default=None, min_length=3, max_length=32)
    garage_id: str | None = Field(default=None, min_length=1, max_length=32)
    claim_type: ClaimType
    incident_date: date
    description: str = Field(min_length=3, max_length=2000)
    reported_at: datetime | None = None
    declarations: DeclarationsIn = Field(default_factory=DeclarationsIn)
    documents_submitted: list[DocumentType] = Field(default_factory=list, max_length=12)
    estimate: list[EstimateLineIn] = Field(default_factory=list, max_length=30)

    @model_validator(mode="after")
    def require_garage_unless_theft(self) -> ClaimCreate:
        if self.claim_type != "theft" and not self.garage_id:
            raise ValueError("garage_id is required unless the claim is a theft")
        return self


class ClaimUpdate(BaseModel):
    """An ops-side change. At least one field must be supplied."""

    model_config = ConfigDict(extra="ignore")

    status: ClaimStatus | None = None
    next_action_owner: NextActionOwner | None = None
    next_action_type: str | None = Field(default=None, max_length=64)
    next_action_text: str | None = Field(default=None, max_length=300)
    public_message: str | None = Field(default=None, max_length=1000)
    internal_note: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def require_a_change(self) -> ClaimUpdate:
        if not self.model_fields_set:
            raise ValueError("Supply at least one field to update")
        if "status" in self.model_fields_set and self.status is None:
            raise ValueError("status cannot be null")
        return self


class PolicySummary(BaseModel):
    policy_no: str
    holder_first_name: str
    city: str
    make_model: str
    reg_no: str
    first_registration_date: str
    idv_inr: int
    start_date: str
    end_date: str
    zero_dep_addon: bool
    ncb_percent: int


class GarageSummary(BaseModel):
    garage_id: str
    name: str
    city: str
    network: bool


class NextActionOut(BaseModel):
    owner: str | None
    type: str | None
    text: str | None


class EstimateLineOut(BaseModel):
    item: str
    part_type: str
    part_type_label: str
    amount_inr: int


class DocumentOut(BaseModel):
    document_type: str
    label: str
    source: str
    submitted: bool
    required: bool


class PhotoOut(BaseModel):
    photo_id: str
    filename: str
    media_type: str
    size_bytes: int
    uploaded_at: str
    url: str


class UploadedDocumentOut(BaseModel):
    document_type: str
    label: str
    filename: str
    media_type: str
    size_bytes: int
    uploaded_at: str
    url: str


class TimelineEventOut(BaseModel):
    event_id: int
    occurred_at: str
    actor: str
    event_type: str
    from_status: str | None
    to_status: str | None
    public_message: str | None
    internal_note: str | None


class CustomerClaimSummary(BaseModel):
    claim_id: str
    claim_type: str
    claim_type_label: str
    incident_date: str
    status: str
    status_label: str
    next_action: NextActionOut
    garage: GarageSummary | None
    created_at: str
    updated_at: str
    photo_count: int
    garage_repair_estimate_inr: int


class CustomerClaimDetail(CustomerClaimSummary):
    description: str
    policy: PolicySummary
    documents: list[DocumentOut]
    missing_documents: list[str]
    estimate_lines: list[EstimateLineOut]
    estimated_payable_inr: int | None
    ncb_at_stake_inr: int | None
    decision_reason: str | None
    ncb_decision: str | None
    uploaded_documents: list[UploadedDocumentOut]
    photos: list[PhotoOut]
    timeline: list[TimelineEventOut]


class CustomerDecisionRequest(BaseModel):
    """The customer's answer to the R6 no-claim-bonus advisory."""

    decision: Literal["proceed", "withdraw"]


class DocumentUploadResponse(BaseModel):
    """The claim state after one document upload, including the re-triage."""

    claim_id: str
    document_type: str
    file_id: str
    status: str
    status_label: str
    next_action: NextActionOut
    missing_documents: list[str]
    uploaded_documents: list[UploadedDocumentOut]


class FiledClaimResponse(BaseModel):
    claim_id: str
    status: str
    flags: list[str]
    estimated_payable_inr: int
    missing_documents: list[str]
    notifications: list[str]
    status_label: str
    next_action: NextActionOut
    policy_no: str
    garage: GarageSummary | None
    created_at: str


class PhotoUploadResponse(BaseModel):
    claim_id: str
    status: str
    status_label: str
    next_action: NextActionOut
    photos: list[PhotoOut]


class PublicTimelineEvent(BaseModel):
    """A timeline row that is safe to show without a verified session."""

    event_id: int
    occurred_at: str
    actor: str
    event_type: str
    from_status: str | None
    to_status: str | None
    public_message: str | None


class ClaimStatusResponse(BaseModel):
    """Public status lookup by claim reference; no personal data."""

    claim_id: str
    claim_type: str
    claim_type_label: str
    status: str
    status_label: str
    status_updated_at: str
    next_action: NextActionOut
    timeline: list[PublicTimelineEvent]
    created_at: str
    updated_at: str


class OpsQueueRow(BaseModel):
    claim_id: str
    policy_no: str
    holder_first_name: str
    make_model: str
    reg_no: str
    claim_type: str
    claim_type_label: str
    status: str
    status_label: str
    next_action: NextActionOut
    garage_name: str | None
    submitted_at: str
    photo_count: int
    garage_repair_estimate_inr: int


class OpsQueueResponse(BaseModel):
    items: list[OpsQueueRow]
    total: int
    counts_by_status: dict[str, int]


class ClaimFlagOut(BaseModel):
    flag: str
    reason: str


class OutboxOut(BaseModel):
    template: str
    recipient: str
    created_at: str


class OpsClaimDetail(BaseModel):
    claim_id: str
    policy: PolicySummary
    garage: GarageSummary | None
    claim_type: str
    claim_type_label: str
    incident_date: str
    reported_at: str
    description: str
    status: str
    status_label: str
    status_updated_at: str
    next_action: NextActionOut
    declarations: dict[str, str | bool | None]
    documents: list[DocumentOut]
    missing_documents: list[str]
    estimate_lines: list[EstimateLineOut]
    garage_repair_estimate_inr: int
    approved_amount_inr: int | None
    estimated_payable_inr: int | None
    ncb_at_stake_inr: int | None
    decision_rule: str | None
    decision_reason: str | None
    ncb_decision: str | None
    flags: list[ClaimFlagOut]
    notifications: list[OutboxOut]
    uploaded_documents: list[UploadedDocumentOut]
    photos: list[PhotoOut]
    timeline: list[TimelineEventOut]
    created_at: str
    updated_at: str


class ConfigResponse(BaseModel):
    demo_mode: bool
    demo_today: str
    claim_types: list[dict[str, object]]
    document_types: list[dict[str, str]]
    part_types: list[dict[str, str]]
    next_action_types: list[dict[str, str]]
    max_upload_bytes: int
    max_photos_per_claim: int


class ResetResponse(BaseModel):
    ok: bool


class RunSlaRequest(BaseModel):
    """The SLA job runs for this instant; it defaults to the current time."""

    now: datetime | None = None


class SlaActionOut(BaseModel):
    claim_id: str
    action: Literal["REMINDER_SENT", "AUTO_CLOSED", "SLA_BREACH"]


class RunSlaResponse(BaseModel):
    actions: list[SlaActionOut]


def _assert_domain_vocabulary() -> None:
    """Fail at import if the schema and domain vocabularies drift."""

    assert set(CLAIM_TYPES) == set(ClaimType.__args__)  # type: ignore[attr-defined]
    assert set(STATUSES) == set(ClaimStatus.__args__)  # type: ignore[attr-defined]
    assert set(DOCUMENT_TYPES) == set(DocumentType.__args__)  # type: ignore[attr-defined]
    assert set(PART_TYPES).issubset(set(PartType.__args__))  # type: ignore[attr-defined]
    assert set(PartType.__args__) - set(PART_TYPES) == {"total"}  # type: ignore[attr-defined]


_assert_domain_vocabulary()
