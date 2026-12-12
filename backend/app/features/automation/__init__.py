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
from app.features.automation.repository import load_existing_claims, store_evaluation

__all__ = [
    "ClaimEvaluation",
    "ClaimFacts",
    "EstimateLineFacts",
    "ExistingClaim",
    "NotificationDraft",
    "PolicyFacts",
    "evaluate_claim",
    "load_existing_claims",
    "missing_documents",
    "store_evaluation",
]
