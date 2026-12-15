"""The workflow's public interface: start a review, then approve it once."""

import threading
import uuid

from langgraph.types import Command

from app.agents.graph import build_graph
from app.domain.documents import SanitizedDocument
from app.domain.review import Approval, AuditCertificate, ReviewResult
from app.llm.client import StructuredLLM
from app.rag.policy_store import PolicyStore


class UnknownReviewError(Exception):
    pass


class NotAwaitingApprovalError(Exception):
    pass


class ReviewService:
    def __init__(self, llm: StructuredLLM, store: PolicyStore):
        self._graph = build_graph(llm, store)
        # Stops two concurrent requests from both approving one review.
        self._approval_lock = threading.Lock()

    def start(self, document: SanitizedDocument) -> ReviewResult:
        """Run the agents and stop at the human approval gate."""
        if not isinstance(document, SanitizedDocument):
            raise TypeError("Only a SanitizedDocument may enter the workflow.")

        thread_id = uuid.uuid4().hex
        state = self._graph.invoke(
            {"document": document.model_dump(mode="json")}, self._config(thread_id)
        )
        return ReviewResult(
            thread_id=thread_id,
            redacted_stats=document.stats,
            sanitized_pages=document.pages,
            extracted_terms=state["terms"],
            risks=state["risks"],
            needs_review=state["needs_review"],
            draft_email=state["draft_email"],
        )

    def approve(self, thread_id: str, approval: Approval) -> AuditCertificate:
        config = self._config(thread_id)
        with self._approval_lock:
            snapshot = self._graph.get_state(config)
            if not snapshot.values:
                raise UnknownReviewError("No review with that id.")
            if snapshot.next != ("dispatch_approval",):
                raise NotAwaitingApprovalError("This review is not awaiting approval.")
            state = self._graph.invoke(Command(resume=approval.model_dump()), config)
        return AuditCertificate.model_validate(state["certificate"])

    def delete(self, thread_id: str) -> None:
        """Forget a review. Safe to repeat: an unknown id is already gone."""
        # Same lock as approve, so a review is never deleted halfway through approval.
        with self._approval_lock:
            self._graph.checkpointer.delete_thread(thread_id)

    @staticmethod
    def _config(thread_id: str) -> dict:
        return {"configurable": {"thread_id": thread_id}}
