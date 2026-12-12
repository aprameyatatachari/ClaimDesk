"""Public automation feature API."""

from app.features.automation.engine import evaluate_claim, missing_documents
from app.features.automation.models import (
    ClaimEvaluation,
    ClaimFacts,
    EstimateLineFacts,
    ExistingClaim,
    NotificationDraft,
    PolicyFacts,
)
from app.features.automation.repository import (
    list_claim_flags,
    list_outbox,
    load_existing_claims,
    replace_evaluation,
    store_evaluation,
)
from app.features.automation.sla import run_sla

__all__ = [
    "ClaimEvaluation",
    "ClaimFacts",
    "EstimateLineFacts",
    "ExistingClaim",
    "NotificationDraft",
    "PolicyFacts",
    "evaluate_claim",
    "list_claim_flags",
    "list_outbox",
    "load_existing_claims",
    "missing_documents",
    "replace_evaluation",
    "run_sla",
    "store_evaluation",
]
