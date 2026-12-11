from app.agents.prompts import EXTRACT_SYSTEM, fence_contract
from app.agents.state import ReviewState
from app.domain.documents import SanitizedDocument
from app.domain.review import ContractTerms
from app.llm.client import StructuredLLM


def make_clause_extractor(llm: StructuredLLM):
    def clause_extractor(state: ReviewState) -> ReviewState:
        document = SanitizedDocument.model_validate(state["document"])
        terms = llm.complete(
            system=EXTRACT_SYSTEM, user=fence_contract(document.pages), schema=ContractTerms
        )
        return {"terms": terms.model_dump(mode="json")}

    return clause_extractor
