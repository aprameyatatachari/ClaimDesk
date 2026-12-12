"""SureDrive vocabulary shared by the API and the seed importer.

Labels are product copy for the two apps; the stored values are the kit's
machine names and must not be renamed.
"""

from __future__ import annotations

CLAIM_TYPES: tuple[str, ...] = ("accident", "theft", "flood", "glass")

CLAIM_TYPE_LABELS: dict[str, str] = {
    "accident": "Accident",
    "theft": "Theft",
    "flood": "Flood or natural calamity",
    "glass": "Broken glass",
}

# Statuses come from the rules playbook so imported seed claims survive unchanged.
STATUSES: tuple[str, ...] = (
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
)

STATUS_LABELS: dict[str, str] = {
    "MANUAL_REVIEW": "In review",
    "DOCS_PENDING": "Documents needed",
    "SENIOR_REVIEW": "Senior review",
    "CUSTOMER_CONFIRMATION_PENDING": "Your decision needed",
    "FAST_TRACK_APPROVED": "Approved · fast track",
    "APPROVED": "Approved",
    "SETTLED": "Settled",
    "REJECTED": "Not payable",
    "REJECT_RECOMMENDED": "Rejection recommended",
    "AUTO_CLOSED": "Closed",
}

# Customer-facing explanation used when an ops change has no public message.
STATUS_PUBLIC_MESSAGES: dict[str, str] = {
    "MANUAL_REVIEW": "Your claim is being reviewed by our claims team.",
    "DOCS_PENDING": "We need a few more details before we can continue.",
    "SENIOR_REVIEW": "Your claim has moved to senior review.",
    "CUSTOMER_CONFIRMATION_PENDING": "We need your decision before we can continue.",
    "FAST_TRACK_APPROVED": "Your claim has been approved.",
    "APPROVED": "Your claim has been approved.",
    "SETTLED": "Your claim has been settled.",
    "REJECTED": "Your claim has been reviewed and closed.",
    "REJECT_RECOMMENDED": "Your claim is with our team for a final decision.",
    "AUTO_CLOSED": "Your claim was closed because we did not hear back in time.",
}

# Statuses where no further action is expected from either side.
CLOSED_STATUSES: frozenset[str] = frozenset({"SETTLED", "REJECTED", "AUTO_CLOSED"})

DOCUMENT_TYPES: tuple[str, ...] = (
    "RC",
    "DRIVING_LICENCE",
    "REPAIR_ESTIMATE",
    "PHOTOS",
    "FIR",
    "BOTH_KEYS",
)

DOCUMENT_LABELS: dict[str, str] = {
    "RC": "Registration certificate",
    "DRIVING_LICENCE": "Driving licence",
    "REPAIR_ESTIMATE": "Repair estimate",
    "PHOTOS": "Damage photos",
    "FIR": "First information report",
    "BOTH_KEYS": "Both vehicle keys",
}

# Playbook B1. Used as guidance in the filing form and as a checklist in ops.
REQUIRED_DOCUMENTS: dict[str, tuple[str, ...]] = {
    "accident": ("RC", "DRIVING_LICENCE", "REPAIR_ESTIMATE", "PHOTOS"),
    "theft": ("RC", "DRIVING_LICENCE", "FIR", "BOTH_KEYS"),
    "flood": ("RC", "PHOTOS", "REPAIR_ESTIMATE"),
    "glass": ("RC", "PHOTOS", "REPAIR_ESTIMATE"),
}

# The seven selectable part types. ``total`` is only used by theft claim estimates.
PART_TYPES: tuple[str, ...] = (
    "plastic",
    "rubber",
    "fibreglass",
    "glass",
    "paint",
    "labour",
    "metal",
)

PART_TYPE_LABELS: dict[str, str] = {
    "plastic": "Plastic",
    "rubber": "Rubber",
    "fibreglass": "Fibreglass",
    "glass": "Glass",
    "paint": "Paint",
    "labour": "Labour",
    "metal": "Metal",
    "total": "Vehicle (total loss)",
}

NEXT_ACTION_OWNERS: tuple[str, ...] = ("customer", "ops")

NEXT_ACTION_TYPES: tuple[str, ...] = (
    "upload_photos",
    "provide_documents",
    "review_claim",
    "confirm_ncb",
    "contact_customer",
)

NEXT_ACTION_LABELS: dict[str, str] = {
    "upload_photos": "Upload photos",
    "provide_documents": "Provide documents",
    "review_claim": "Review the claim",
    "confirm_ncb": "Confirm next step",
    "contact_customer": "Contact the customer",
}

CLAIM_FILED_PUBLIC_MESSAGE = "Claim filed. We have your request and will review it."

UPLOAD_RECEIVED_PUBLIC_MESSAGE = "We received your photos and passed them to the reviewer."
DOCUMENT_RECEIVED_PUBLIC_MESSAGE = "We received your document and passed it to the reviewer."


def status_label(status: str) -> str:
    """Return the readable label for a stored status."""

    return STATUS_LABELS.get(status, status.replace("_", " ").title())
