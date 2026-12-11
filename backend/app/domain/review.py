"""Models for the review workflow.

Classes the LLM fills in declare every field without a default, because strict
structured output requires all properties to be present (nullable is fine).
"""

from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.domain.documents import Page, RedactionStats


class Severity(StrEnum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class FindingType(StrEnum):
    VIOLATION = "violation"
    MISSING_CLAUSE = "missing_clause"


# --- LLM response schemas ---


class ContractTerms(BaseModel):
    vendor_name: str | None
    payment_terms_days: int | None
    liability_cap: str | None
    termination_notice_days: int | None
    governing_law: str | None


class ProposedFinding(BaseModel):
    """What the model claims. Not trusted until verified."""

    finding_type: FindingType
    explanation: str
    exact_quote: str | None


class PolicyAssessment(BaseModel):
    """One policy's verdict; an empty `breaches` list means compliant."""

    policy_id: str
    breaches: list[ProposedFinding]


class AuditResponse(BaseModel):
    # One entry per policy, so code can tell "compliant" from "never checked".
    assessments: list[PolicyAssessment]


class EmailDraft(BaseModel):
    body: str


# --- Verified results ---


class RiskFinding(BaseModel):
    risk_id: str
    severity: Severity
    category: str
    policy_reference: str
    explanation: str
    finding_type: FindingType
    # Both are None only for a missing clause.
    exact_quote: str | None
    page_number: int | None


class UnverifiedFinding(BaseModel):
    """A claim that failed verification; shown to the reviewer, never drafted."""

    policy_reference: str
    explanation: str
    claimed_quote: str | None
    reason: str


class ReviewResult(BaseModel):
    thread_id: str
    status: Literal["WAITING_FOR_APPROVAL"] = "WAITING_FOR_APPROVAL"
    redacted_stats: RedactionStats
    sanitized_pages: tuple[Page, ...]
    extracted_terms: ContractTerms
    risks: list[RiskFinding]
    needs_review: list[UnverifiedFinding]
    draft_email: str


class Approval(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    approved_email_body: str = Field(min_length=1)
    reviewer_name: str = Field(min_length=1)


class AuditCertificate(BaseModel):
    thread_id: str
    status: Literal["APPROVED_AND_LOGGED"] = "APPROVED_AND_LOGGED"
    reviewer_name: str
    approved_email_body: str
    approved_at: datetime
    risk_count: int
    redaction_count: int
