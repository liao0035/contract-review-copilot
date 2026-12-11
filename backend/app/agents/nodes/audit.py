"""Asks the model for breaches, then keeps only what code can stand behind."""

from app.agents.citations import locate_quote
from app.agents.policy_rules import rule_for, severity_for
from app.agents.prompts import AUDIT_SYSTEM, fence_contract
from app.agents.state import ReviewState
from app.domain.documents import Page, SanitizedDocument
from app.domain.review import (
    AuditResponse,
    ContractTerms,
    FindingType,
    PolicyAssessment,
    RiskFinding,
    Severity,
    UnverifiedFinding,
)
from app.llm.client import StructuredLLM
from app.rag.policy_store import Policy, PolicyStore

_SEVERITY_ORDER = list(Severity)


def _audit_prompt(document: SanitizedDocument, terms: ContractTerms, store: PolicyStore) -> str:
    policies = "\n".join(f"- {p.policy_id} ({p.title}): {p.text}" for p in store.all())
    # Retrieval only adds hints; coverage never depends on it.
    hints = []
    for name, value in terms.model_dump().items():
        if name != "vendor_name" and value is not None:
            related = store.search(f"{name.replace('_', ' ')}: {value}")
            hints.append(f"- {name}={value}: see {', '.join(p.policy_id for p in related)}")
    return (
        f"<policies>\n{policies}\n</policies>\n"
        f"<hints>\n{chr(10).join(hints)}\n</hints>\n"
        f"{fence_contract(document.pages)}"
    )


def _verify(
    assessments: list[PolicyAssessment],
    pages: tuple[Page, ...],
    terms: ContractTerms,
    policies: dict[str, Policy],
) -> tuple[list[RiskFinding], list[UnverifiedFinding]]:
    verified: list[dict] = []
    rejected: list[UnverifiedFinding] = []

    proposed = [(a.policy_id, breach) for a in assessments for breach in a.breaches]
    for policy_id, finding in proposed:
        reference = f"Policy {policy_id}"
        policy = policies.get(policy_id)
        match = None
        reason = None

        if policy is None:
            reason = "No such policy."
        elif finding.finding_type is FindingType.MISSING_CLAUSE:
            if not rule_for(policy_id).can_be_missing:
                reason = "This policy cannot be breached by omission."
        else:
            match = locate_quote(finding.exact_quote, pages)
            if match is None:
                reason = "The quoted text was not found in the contract."

        if reason:
            rejected.append(
                UnverifiedFinding(
                    policy_reference=reference,
                    explanation=finding.explanation,
                    claimed_quote=finding.exact_quote,
                    reason=reason,
                )
            )
            continue

        verified.append(
            {
                "severity": severity_for(policy_id, terms),
                "category": policy.title,
                "policy_reference": reference,
                "explanation": finding.explanation,
                "finding_type": finding.finding_type,
                "exact_quote": match.text if match else None,
                "page_number": match.page_number if match else None,
            }
        )

    assessed = {a.policy_id for a in assessments}
    rejected += [
        UnverifiedFinding(
            policy_reference=f"Policy {policy_id}",
            explanation=f"{policy.title} must be checked manually.",
            claimed_quote=None,
            reason="The model did not assess this policy.",
        )
        for policy_id, policy in policies.items()
        if policy_id not in assessed
    ]

    verified.sort(key=lambda r: (_SEVERITY_ORDER.index(r["severity"]), r["policy_reference"]))
    risks = [RiskFinding(risk_id=f"R{n}", **r) for n, r in enumerate(verified, start=1)]
    return risks, rejected


def make_compliance_auditor(llm: StructuredLLM, store: PolicyStore):
    def compliance_auditor(state: ReviewState) -> ReviewState:
        document = SanitizedDocument.model_validate(state["document"])
        terms = ContractTerms.model_validate(state["terms"])
        response = llm.complete(
            system=AUDIT_SYSTEM,
            user=_audit_prompt(document, terms, store),
            schema=AuditResponse,
        )
        policies = {p.policy_id: p for p in store.all()}
        risks, rejected = _verify(response.assessments,document.pages, terms, policies)
        return {
            "risks": [r.model_dump(mode="json") for r in risks],
            "needs_review": [r.model_dump(mode="json") for r in rejected],
        }

    return compliance_auditor
