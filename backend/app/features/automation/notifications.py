"""Customer notification drafts from playbook B4.

Rejections never produce an automatic customer message. A human must confirm
the rejection first.
"""

from __future__ import annotations

from app.features.automation.models import NotificationDraft

ACK_TEMPLATE = "ACK"
DOCS_MISSING_TEMPLATE = "DOCS_MISSING"
APPROVED_TEMPLATE = "APPROVED"
NCB_ADVISORY_TEMPLATE = "NCB_ADVISORY"
REMINDER_TEMPLATE = "REMINDER"
AUTO_CLOSED_TEMPLATE = "AUTO_CLOSED"
SLA_BREACH_TEMPLATE = "SLA_BREACH"

CUSTOMER_RECIPIENT = "customer"
OPS_LEAD_RECIPIENT = "ops_lead"


def new_claim_notifications(
    status: str,
    estimated_payable_inr: int,
    ncb_at_stake_inr: int,
    missing_documents: tuple[str, ...],
) -> tuple[NotificationDraft, ...]:
    """Build the outbox messages required for a freshly filed claim."""

    drafts = [NotificationDraft(ACK_TEMPLATE, CUSTOMER_RECIPIENT, {"status": status})]

    if status == "DOCS_PENDING":
        drafts.append(
            NotificationDraft(
                DOCS_MISSING_TEMPLATE,
                CUSTOMER_RECIPIENT,
                {"missing_documents": list(missing_documents)},
            )
        )
    elif status == "FAST_TRACK_APPROVED":
        drafts.append(
            NotificationDraft(
                APPROVED_TEMPLATE,
                CUSTOMER_RECIPIENT,
                {"estimated_payable_inr": estimated_payable_inr},
            )
        )
    elif status == "CUSTOMER_CONFIRMATION_PENDING":
        drafts.append(
            NotificationDraft(
                NCB_ADVISORY_TEMPLATE,
                CUSTOMER_RECIPIENT,
                {
                    "estimated_payable_inr": estimated_payable_inr,
                    "ncb_at_stake_inr": ncb_at_stake_inr,
                },
            )
        )
    # REJECT_RECOMMENDED intentionally gets only the ACK; no rejection message.

    return tuple(drafts)
