"""Wiring only; behaviour lives in the nodes."""

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from app.agents.nodes.approval import dispatch_approval
from app.agents.nodes.audit import make_compliance_auditor
from app.agents.nodes.draft import make_negotiation_drafter
from app.agents.nodes.extract import make_clause_extractor
from app.agents.state import ReviewState
from app.llm.client import StructuredLLM
from app.rag.policy_store import PolicyStore


def build_graph(llm: StructuredLLM, store: PolicyStore):
    builder = StateGraph(ReviewState)
    builder.add_node("clause_extractor", make_clause_extractor(llm))
    builder.add_node("compliance_auditor", make_compliance_auditor(llm, store))
    builder.add_node("negotiation_drafter", make_negotiation_drafter(llm))
    builder.add_node("dispatch_approval", dispatch_approval)

    builder.add_edge(START, "clause_extractor")
    builder.add_edge("clause_extractor", "compliance_auditor")
    builder.add_edge("compliance_auditor", "negotiation_drafter")
    builder.add_edge("negotiation_drafter", "dispatch_approval")
    builder.add_edge("dispatch_approval", END)

    # In memory: reviews are lost on restart, which is acceptable for the demo.
    return builder.compile(checkpointer=InMemorySaver())
