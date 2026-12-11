"""Severity is a business rule, so it lives in code and not in the model."""

from dataclasses import dataclass

from app.domain.review import ContractTerms, Severity


@dataclass(frozen=True)
class PolicyRule:
    severity: Severity
    # True if the contract is required to say something, so silence is a breach.
    can_be_missing: bool


_RULES = {
    "1.1": PolicyRule(Severity.HIGH, can_be_missing=True),
    "1.2": PolicyRule(Severity.MEDIUM, can_be_missing=True),
    "2.1": PolicyRule(Severity.HIGH, can_be_missing=False),  # no cap is acceptable
    "3.1": PolicyRule(Severity.HIGH, can_be_missing=True),
    "3.2": PolicyRule(Severity.HIGH, can_be_missing=True),
    "4.1": PolicyRule(Severity.MEDIUM, can_be_missing=True),
    "4.2": PolicyRule(Severity.MEDIUM, can_be_missing=True),
}

# A policy added to the document without a rule here still gets reviewed.
_DEFAULT_RULE = PolicyRule(Severity.MEDIUM, can_be_missing=False)


def rule_for(policy_id: str) -> PolicyRule:
    return _RULES.get(policy_id, _DEFAULT_RULE)


def severity_for(policy_id: str, terms: ContractTerms) -> Severity:
    days = terms.payment_terms_days
    # Policy 1.1: under 30 days is HIGH; 30-44 misses Net 45 but is MEDIUM.
    if policy_id == "1.1" and days is not None and days >= 30:
        return Severity.MEDIUM
    return rule_for(policy_id).severity
