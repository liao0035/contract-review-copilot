from datetime import UTC, datetime

from langchain_core.runnables import RunnableConfig
from langgraph.types import interrupt

from app.agents.state import ReviewState
from app.domain.review import Approval, AuditCertificate


def dispatch_approval(state: ReviewState, config: RunnableConfig) -> ReviewState:
    """The human gate. Records the decision; nothing is actually sent.

    On resume LangGraph re-runs this node from the top, so nothing with side
    effects may come before `interrupt`.
    """
    approval = Approval.model_validate(interrupt({"draft_email": state["draft_email"]}))
    certificate = AuditCertificate(
        thread_id=config["configurable"]["thread_id"],
        reviewer_name=approval.reviewer_name,
        approved_email_body=approval.approved_email_body,
        approved_at=datetime.now(UTC),
        risk_count=len(state["risks"]),
        redaction_count=state["document"]["stats"]["total"],
    )
    return {"certificate": certificate.model_dump(mode="json")}
