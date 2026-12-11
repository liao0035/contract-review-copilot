"""Run one review of the sample contract against the real model.

Usage (from backend/): .venv/bin/python -m scripts.run_demo
"""

import sys

from app.agents.service import ReviewService
from app.core.config import BACKEND_DIR, Settings
from app.ingestion.service import ingest
from app.llm.client import LLMError, OpenAICompatibleLLM
from app.rag.policy_store import PolicyStore, load_policies, persistent_client

SAMPLE = BACKEND_DIR.parent / "sample_docs" / "sample_vendor_contract.txt"


def main() -> int:
    settings = Settings()
    try:
        llm = OpenAICompatibleLLM.from_settings(settings)
        store = PolicyStore(
            load_policies(settings.policy_path), persistent_client(settings.chroma_path)
        )
        review = ReviewService(llm, store).start(ingest(SAMPLE.name, SAMPLE.read_bytes()))
    except LLMError as error:
        print(error, file=sys.stderr)
        return 1

    print(f"Model: {settings.llm_model} | PII masked: {review.redacted_stats.total}")
    print(f"Terms: {review.extracted_terms.model_dump()}\n")
    for risk in review.risks:
        quote = f'p{risk.page_number} "{risk.exact_quote}"' if risk.exact_quote else "(missing)"
        print(f"{risk.severity:6} {risk.policy_reference}  {quote}")
    for finding in review.needs_review:
        print(f"CHECK  {finding.policy_reference}  {finding.reason}")
    print(f"\n{review.draft_email}\n\nStatus: {review.status}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
