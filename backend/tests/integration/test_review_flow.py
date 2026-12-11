import pytest

from app.agents.service import NotAwaitingApprovalError, ReviewService, UnknownReviewError
from app.domain.review import (
    Approval,
    AuditResponse,
    ContractTerms,
    EmailDraft,
    FindingType,
    PolicyAssessment,
    ProposedFinding,
    Severity,
)
from app.ingestion.parsers import parse_document
from app.ingestion.service import ingest
from app.llm.fake import FakeLLM

TERMS = ContractTerms(
    vendor_name="Apex Cloud Analytics Inc.",
    payment_terms_days=15,
    liability_cap="$10,000 USD",
    termination_notice_days=90,
    governing_law="State of Delaware",
)


def _breach(quote, kind=FindingType.VIOLATION, explanation="why"):
    return ProposedFinding(finding_type=kind, explanation=explanation, exact_quote=quote)


def _assess(policy_id, *breaches):
    return PolicyAssessment(policy_id=policy_id, breaches=list(breaches))


AUDIT = AuditResponse(
    assessments=[
        _assess("4.2", _breach("laws of the State of Delaware")),
        _assess("1.1", _breach("due within fifteen (15) days of invoice date (Net 15)")),
        _assess("3.2", _breach(None, FindingType.MISSING_CLAUSE)),
        _assess("3.1", _breach("data is stored on the moon")),  # fabricated
        _assess("2.1", _breach(None, FindingType.MISSING_CLAUSE)),  # absence of a cap is fine
        _assess("8.8", _breach("laws of the State of Delaware")),  # no such policy
        _assess("1.2"),  # assessed, compliant
        _assess("4.1"),
    ]
)


@pytest.fixture
def llm():
    return FakeLLM(
        {ContractTerms: TERMS, AuditResponse: AUDIT, EmailDraft: EmailDraft(body="Dear vendor")}
    )


@pytest.fixture
def service(llm, policy_store):
    return ReviewService(llm, policy_store)


@pytest.fixture
def document(sample_contract):
    return ingest("sample_vendor_contract.txt", sample_contract)


APPROVAL = Approval(approved_email_body="Final text", reviewer_name="Reviewer")


def test_pauses_for_approval_with_verified_findings(service, document):
    review = service.start(document)

    assert review.status == "WAITING_FOR_APPROVAL"
    assert review.extracted_terms == TERMS
    assert review.draft_email == "Dear vendor"
    assert review.redacted_stats.total == 3
    # Sorted by severity; severity and page come from code, not the model.
    assert [(r.policy_reference, r.severity, r.page_number) for r in review.risks] == [
        ("Policy 1.1", Severity.HIGH, 1),
        ("Policy 3.2", Severity.HIGH, None),
        ("Policy 4.2", Severity.MEDIUM, 1),
    ]
    assert [r.risk_id for r in review.risks] == ["R1", "R2", "R3"]


def test_unverifiable_findings_are_kept_aside_and_not_drafted(service, document, llm):
    review = service.start(document)

    assert [f.policy_reference for f in review.needs_review] == [
        "Policy 3.1",
        "Policy 2.1",
        "Policy 8.8",
    ]
    drafter_prompt = llm.calls[-1].user
    assert "Policy 1.1" in drafter_prompt
    assert "moon" not in drafter_prompt and "Policy 3.1" not in drafter_prompt


def test_model_never_sees_raw_pii(service, document, llm):
    service.start(document)

    sent = "".join(call.system + call.user for call in llm.calls)
    assert len(llm.calls) == 3
    for value in ["s.jenkins@apexcloud-demo.ca", "555-0198", "99482710"]:
        assert value not in sent


def test_approval_produces_certificate_exactly_once(service, document):
    review = service.start(document)

    certificate = service.approve(review.thread_id, APPROVAL)

    assert certificate.status == "APPROVED_AND_LOGGED"
    assert certificate.approved_email_body == "Final text"
    assert certificate.reviewer_name == "Reviewer"
    assert certificate.approved_at.tzinfo is not None
    assert (certificate.risk_count, certificate.redaction_count) == (3, 3)
    with pytest.raises(NotAwaitingApprovalError):
        service.approve(review.thread_id, APPROVAL)


def test_unknown_review_cannot_be_approved(service):
    with pytest.raises(UnknownReviewError):
        service.approve("nope", APPROVAL)


def test_blank_approval_is_invalid():
    with pytest.raises(ValueError):
        Approval(approved_email_body="  ", reviewer_name="x")


def test_unredacted_document_is_refused(service, sample_contract):
    with pytest.raises(TypeError):
        service.start(parse_document("c.txt", sample_contract))


def test_policy_the_model_skipped_is_flagged(policy_store, document):
    audit = AuditResponse(assessments=AUDIT.assessments[:-2])  # drops 1.2 and 4.1
    llm = FakeLLM(
        {ContractTerms: TERMS, AuditResponse: audit, EmailDraft: EmailDraft(body="Dear vendor")}
    )

    review = ReviewService(llm, policy_store).start(document)

    skipped = [f for f in review.needs_review if f.reason == "The model did not assess this policy."]
    assert [f.policy_reference for f in skipped] == ["Policy 1.2", "Policy 4.1"]


def test_one_policy_can_have_several_breaches(policy_store, document):
    audit = AuditResponse(
        assessments=[
            _assess(
                "4.1",
                _breach("at least ninety (90) days prior"),
                _breach(None, FindingType.MISSING_CLAUSE),
            )
        ]
    )
    llm = FakeLLM(
        {ContractTerms: TERMS, AuditResponse: audit, EmailDraft: EmailDraft(body="Dear vendor")}
    )

    review = ReviewService(llm, policy_store).start(document)

    assert [(r.policy_reference, r.finding_type) for r in review.risks] == [
        ("Policy 4.1", FindingType.VIOLATION),
        ("Policy 4.1", FindingType.MISSING_CLAUSE),
    ]
