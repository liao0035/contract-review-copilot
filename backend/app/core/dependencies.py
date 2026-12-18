"""Shared FastAPI dependencies."""

import threading
from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from app.agents.service import ReviewService
from app.core.config import Settings
from app.core.daily_limit import DailyLimit
from app.core.errors import ServiceUnavailableError
from app.llm.client import LLMError, OpenAICompatibleLLM
from app.rag.policy_store import PolicyStore, load_policies, persistent_client

_service_lock = threading.Lock()
_review_service: ReviewService | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def get_daily_limit() -> DailyLimit | None:
    """The one counter of this process, or None when no cap is configured."""
    settings = get_settings()
    if settings.daily_analysis_limit is None:
        return None
    return DailyLimit(settings.daily_analysis_limit, settings.daily_limit_timezone)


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
