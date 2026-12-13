"""Shared FastAPI dependencies."""

import threading
from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from app.agents.service import ReviewService
from app.core.config import Settings
from app.core.errors import ServiceUnavailableError
from app.llm.client import LLMError, OpenAICompatibleLLM
from app.rag.policy_store import PolicyStore, load_policies, persistent_client

_service_lock = threading.Lock()
_review_service: ReviewService | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()


def get_review_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> ReviewService:
    """Return the one service of this process; it holds the pending reviews.

    Built on first use so the health check works without an API key. The lock
    stops two first requests from each building their own.
    """
    global _review_service
    with _service_lock:
        if _review_service is None:
            try:
                llm = OpenAICompatibleLLM.from_settings(settings)
            except LLMError as error:
                raise ServiceUnavailableError(str(error)) from None
            store = PolicyStore(
                load_policies(settings.policy_path),
                persistent_client(settings.chroma_path),
            )
            _review_service = ReviewService(llm, store)
    return _review_service
