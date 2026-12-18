import pytest
from fastapi.testclient import TestClient

from app.agents.service import ReviewService
from app.core import dependencies
from app.core.config import MAX_UPLOAD_BYTES, Settings
from app.core.daily_limit import DailyLimit
from app.core.dependencies import get_daily_limit, get_review_service, get_settings
from app.domain.review import (
    AuditResponse,
    ContractTerms,
    EmailDraft,
    FindingType,
    PolicyAssessment,
    ProposedFinding,
)
from app.llm.client import LLMError
from app.llm.fake import FakeLLM
from app.main import app

RAW_PII = ["s.jenkins@apexcloud-demo.ca", "555-0198", "99482710"]
APPROVAL = {"approved_email_body": "Final text", "reviewer_name": "Reviewer"}


class FailingLLM:
    def complete(self, **_kwargs):
        raise LLMError("LLM request failed (APITimeoutError).")


@pytest.fixture
def llm():
    breach = ProposedFinding(
        finding_type=FindingType.VIOLATION,
        explanation="why",
        exact_quote="laws of the State of Delaware",
    )
    return FakeLLM(
        {
            ContractTerms: ContractTerms(
                vendor_name="Apex",
                payment_terms_days=15,
                liability_cap=None,
                termination_notice_days=90,
                governing_law="Delaware",
            ),
            AuditResponse: AuditResponse(
                assessments=[PolicyAssessment(policy_id="4.2", breaches=[breach])]
            ),
            EmailDraft: EmailDraft(body="Dear vendor"),
        }
    )


def _client(service: ReviewService) -> TestClient:
    app.dependency_overrides[get_review_service] = lambda: service
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def client(llm, policy_store):
    yield _client(ReviewService(llm, policy_store))
    app.dependency_overrides.clear()


def _upload(client, name, data):
    return client.post("/api/contracts/analyze", files={"file": (name, data)})


def _assert_error(response, status):
    assert response.status_code == status
    assert list(response.json()) == ["error"]
    assert response.json()["error"]["message"]


def test_health(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"data": {"status": "ok"}}


def test_analyze_upload_returns_redacted_review(client, sample_contract):
    response = _upload(client, "contract.txt", sample_contract)

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["status"] == "WAITING_FOR_APPROVAL"
    assert data["redacted_stats"]["total"] == 3
    assert data["risks"][0]["page_number"] == 1
    assert data["draft_email"] == "Dear vendor"
    assert not any(value in response.text for value in RAW_PII)


def test_analyze_pdf(client, make_pdf):
    response = _upload(client, "contract.pdf", make_pdf("Mail a@b.com today"))

    assert response.status_code == 200
    page = response.json()["data"]["sanitized_pages"][0]
    assert "[REDACTED_EMAIL]" in page["text"]


def test_analyze_demo_contract(client):
    response = client.post("/api/contracts/analyze?use_demo=true")

    assert response.status_code == 200
    assert response.json()["data"]["redacted_stats"]["total"] == 3


def test_approve_once(client):
    thread_id = client.post("/api/contracts/analyze?use_demo=true").json()["data"][
        "thread_id"
    ]
    url = f"/api/contracts/{thread_id}/approve"

    first = client.post(url, json=APPROVAL)

    assert first.status_code == 200
    assert first.json()["data"]["status"] == "APPROVED_AND_LOGGED"
    assert first.json()["data"]["approved_email_body"] == "Final text"
    _assert_error(client.post(url, json=APPROVAL), 409)


def test_delete_review_forgets_it(client):
    thread_id = client.post("/api/contracts/analyze?use_demo=true").json()["data"][
        "thread_id"
    ]

    deleted = client.delete(f"/api/contracts/{thread_id}")

    assert deleted.status_code == 200
    assert deleted.json() == {"data": None}
    # The review is gone, so it can no longer be approved.
    _assert_error(
        client.post(f"/api/contracts/{thread_id}/approve", json=APPROVAL), 404
    )


def test_delete_unknown_review_is_not_an_error(client):
    first = client.delete("/api/contracts/nope")
    second = client.delete("/api/contracts/nope")

    assert first.status_code == second.status_code == 200


def test_cors_allows_delete_from_the_web_app(client):
    response = client.options(
        "/api/contracts/nope",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "DELETE",
        },
    )

    assert response.status_code == 200
    assert "DELETE" in response.headers["access-control-allow-methods"]


def test_approve_unknown_review(client):
    _assert_error(client.post("/api/contracts/nope/approve", json=APPROVAL), 404)


def test_invalid_approval_does_not_echo_input(client):
    response = client.post(
        "/api/contracts/nope/approve",
        json={"approved_email_body": "secret clause", "reviewer_name": " "},
    )

    _assert_error(response, 422)
    assert "reviewer_name" in response.json()["error"]["message"]
    assert "secret clause" not in response.text


def test_analyze_needs_exactly_one_source(client, sample_contract):
    _assert_error(client.post("/api/contracts/analyze"), 400)
    _assert_error(
        client.post(
            "/api/contracts/analyze?use_demo=true",
            files={"file": ("c.txt", sample_contract)},
        ),
        400,
    )


@pytest.mark.parametrize(
    ("name", "data", "status"),
    [
        ("contract.docx", b"text", 415),
        ("contract.pdf", b"not a pdf", 422),
        ("contract.txt", b"   ", 422),
    ],
)
def test_bad_documents(client, name, data, status):
    _assert_error(_upload(client, name, data), status)


def test_oversized_upload(client):
    response = _upload(client, "big.txt", b"a" * (MAX_UPLOAD_BYTES + 1))

    _assert_error(response, 413)


def test_oversized_chunked_upload(client):
    # No Content-Length: the limit must apply to the bytes actually received.
    def body():
        yield (
            b'--x\r\nContent-Disposition: form-data; name="file"; '
            b'filename="big.txt"\r\n\r\n'
        )
        yield b"a" * (MAX_UPLOAD_BYTES + 1)
        yield b"\r\n--x--\r\n"

    response = client.post(
        "/api/contracts/analyze",
        content=body(),
        headers={"Content-Type": "multipart/form-data; boundary=x"},
    )

    assert "content-length" not in response.request.headers
    _assert_error(response, 413)


def test_unknown_route(client):
    _assert_error(client.get("/api/nope"), 404)


def test_cors_allows_the_frontend_only(client):
    allowed = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    other = client.get("/api/health", headers={"Origin": "http://evil.example"})

    assert allowed.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "access-control-allow-origin" not in other.headers


def test_model_failure_is_a_bad_gateway(policy_store):
    client = _client(ReviewService(FailingLLM(), policy_store))

    response = client.post("/api/contracts/analyze?use_demo=true")

    app.dependency_overrides.clear()
    _assert_error(response, 502)


@pytest.mark.parametrize(
    ("code", "status"),
    [
        ("quota_exceeded", 429),
        ("service_busy", 503),
        ("invalid_credentials", 502),
    ],
)
def test_model_failure_reports_its_kind(policy_store, code, status):
    class KindLLM:
        def complete(self, **_kwargs):
            raise LLMError("Readable message.", code)

    client = _client(ReviewService(KindLLM(), policy_store))

    response = client.post("/api/contracts/analyze?use_demo=true")

    app.dependency_overrides.clear()
    _assert_error(response, status)
    assert response.json()["error"] == {"message": "Readable message.", "code": code}


def test_daily_limit_stops_analyses_and_reports_why(client):
    # One shared counter, as in the app (`get_daily_limit` is cached).
    shared = DailyLimit(2, "America/Toronto")
    app.dependency_overrides[get_daily_limit] = lambda: shared

    first = client.post("/api/contracts/analyze?use_demo=true")
    second = client.post("/api/contracts/analyze?use_demo=true")
    third = client.post("/api/contracts/analyze?use_demo=true")

    assert first.status_code == second.status_code == 200
    _assert_error(third, 429)
    assert third.json()["error"]["code"] == "daily_limit_reached"
    assert "2 analyses" in third.json()["error"]["message"]


def test_rejected_file_does_not_use_up_the_daily_limit(client, sample_contract):
    shared = DailyLimit(1, "America/Toronto")
    app.dependency_overrides[get_daily_limit] = lambda: shared

    _assert_error(_upload(client, "notes.docx", b"x"), 415)
    allowed = _upload(client, "contract.txt", sample_contract)

    assert allowed.status_code == 200


def test_unexpected_failure_hides_details(policy_store):
    # A FakeLLM with no canned responses raises KeyError.
    client = _client(ReviewService(FakeLLM({}), policy_store))

    response = client.post("/api/contracts/analyze?use_demo=true")

    app.dependency_overrides.clear()
    _assert_error(response, 500)
    assert response.json()["error"]["message"] == "Internal server error."


def test_missing_api_key_is_service_unavailable(monkeypatch):
    monkeypatch.setattr(dependencies, "_review_service", None)
    app.dependency_overrides[get_settings] = lambda: Settings(llm_api_key=None)
    client = TestClient(app)

    analyze = client.post("/api/contracts/analyze?use_demo=true")
    health = client.get("/api/health")

    app.dependency_overrides.clear()
    _assert_error(analyze, 503)
    assert health.status_code == 200
