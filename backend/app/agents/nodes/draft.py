from app.agents.prompts import DRAFT_SYSTEM
from app.agents.state import ReviewState
from app.domain.review import EmailDraft, Severity
from app.llm.client import StructuredLLM

_NO_ISSUES = "No high or medium risk issues were identified.\n\nProcurement Team"


def make_negotiation_drafter(llm: StructuredLLM):
    def negotiation_drafter(state: ReviewState) -> ReviewState:
        issues = [r for r in state["risks"] if r["severity"] != Severity.LOW]
        if not issues:
            return {"draft_email": _NO_ISSUES}

        listed = "\n".join(
            f"- {r['severity']} | {r['policy_reference']} {r['category']}: {r['explanation']}"
            + (f' Current wording: "{r["exact_quote"]}"' if r["exact_quote"] else " (Not stated.)")
            for r in issues
        )
        vendor = state["terms"].get("vendor_name") or "the vendor"
        draft = llm.complete(
            system=DRAFT_SYSTEM, user=f"Vendor: {vendor}\nIssues:\n{listed}", schema=EmailDraft
        )
        return {"draft_email": draft.body}

    return negotiation_drafter
