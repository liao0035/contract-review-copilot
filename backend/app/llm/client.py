"""Structured-output access to any OpenAI-compatible chat endpoint."""

import logging
from typing import Protocol, TypeVar

import openai
from pydantic import BaseModel, ValidationError

from app.core.config import Settings

T = TypeVar("T", bound=BaseModel)

logger = logging.getLogger(__name__)

# What the reviewer is told for each kind of failure.
_USER_MESSAGES = {
    "quota_exceeded": (
        "The AI usage quota for this month has been reached, so contracts "
        "cannot be analyzed right now. Try again next month or contact the "
        "administrator."
    ),
    "invalid_credentials": (
        "The AI service key is invalid or has expired. Contact the "
        "administrator."
    ),
    "service_busy": (
        "The AI service is busy or did not answer in time. Try again in a "
        "few minutes."
    ),
    "llm_failed": "The AI service could not complete the review. Try again.",
}

# Words a provider uses when money, not speed, is the problem. "rate limit" is
# deliberately absent: it means "too fast", which waiting fixes.
_QUOTA_WORDS = (
    "spend limit",
    "spend cap",
    "usage limit",
    "credit",
    "balance",
    "billing",
    "quota",
)


class LLMError(Exception):
    """Messages must never include prompt or response content.

    `code` is the kind of failure (a key of `_USER_MESSAGES`), so the API can
    tell the frontend what happened without it parsing the message.
    """

    def __init__(self, message: str, code: str = "llm_failed"):
        super().__init__(message)
        self.code = code


def _looks_like_quota_error(exc: openai.APIStatusError) -> bool:
    """Best guess that the spend cap or the prepaid balance is used up.

    Unverified against the OpenAI-compatible endpoint: the provider docs only
    describe the native API, where a spend-cap 429 has no `retry-after` header
    and a plain rate limit does.
    """
    if exc.status_code not in (400, 402, 429):
        return False
    if exc.status_code == 429 and "retry-after" not in exc.response.headers:
        return True
    text = f"{exc.code or ''} {exc.type or ''} {exc.message}".lower()
    return any(word in text for word in _QUOTA_WORDS)


def _classify(exc: Exception) -> str:
    if isinstance(exc, (openai.AuthenticationError, openai.PermissionDeniedError)):
        return "invalid_credentials"
    # A timeout is a kind of connection error.
    if isinstance(exc, openai.APIConnectionError):
        return "service_busy"
    if isinstance(exc, openai.APIStatusError):
        if _looks_like_quota_error(exc):
            return "quota_exceeded"
        if exc.status_code == 429 or exc.status_code >= 500:
            return "service_busy"
    return "llm_failed"


class StructuredLLM(Protocol):
    def complete(self, *, system: str, user: str, schema: type[T]) -> T: ...


class OpenAICompatibleLLM:
    def __init__(self, *, model: str, client: openai.OpenAI):
        self._model = model
        self._client = client

    @classmethod
    def from_settings(cls, settings: Settings) -> "OpenAICompatibleLLM":
        api_key = settings.llm_api_key.get_secret_value() if settings.llm_api_key else None
        base_url = settings.llm_base_url
        model = settings.llm_model
        if not (api_key and base_url and model):
            missing = [
                name
                for name, value in (
                    ("LLM_API_KEY", api_key),
                    ("LLM_BASE_URL", base_url),
                    ("LLM_MODEL", model),
                )
                if not value
            ]
            raise LLMError(f"{', '.join(missing)} not set (see backend/.env.example).")
        client = openai.OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=90,
            max_retries=2,
        )
        return cls(model=model, client=client)

    def complete(self, *, system: str, user: str, schema: type[T]) -> T:
        try:
            response = self._client.chat.completions.parse(
                model=self._model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                response_format=schema,
            )
        except (openai.OpenAIError, ValidationError) as exc:
            kind = _classify(exc)
            # Identifiers only, never `exc.message`: it may echo contract text.
            # This is how the first real quota error gets verified.
            logger.warning(
                "LLM request failed: kind=%s exception=%s status=%s type=%s code=%s",
                kind,
                type(exc).__name__,
                getattr(exc, "status_code", None),
                getattr(exc, "type", None),
                getattr(exc, "code", None),
            )
            # `from None`: the original message may echo contract text.
            raise LLMError(_USER_MESSAGES[kind], kind) from None

        parsed = response.choices[0].message.parsed
        if parsed is None:
            raise LLMError("The model returned no structured output.")
        return parsed
