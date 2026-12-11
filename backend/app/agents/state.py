"""Graph state. Plain JSON-compatible values so any checkpointer can store it."""

from typing import TypedDict


class ReviewState(TypedDict, total=False):
    document: dict  # SanitizedDocument: redacted text only, never raw
    terms: dict  # ContractTerms
    risks: list[dict]  # RiskFinding
    needs_review: list[dict]  # UnverifiedFinding
    draft_email: str
    certificate: dict  # AuditCertificate, set only after human approval
