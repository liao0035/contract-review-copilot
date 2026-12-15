"""Structured-output access to any OpenAI-compatible chat endpoint."""

from typing import Protocol, TypeVar

import openai
from pydantic import BaseModel, ValidationError

from app.core.config import Settings

T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    """Messages must never include prompt or response content."""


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
            status = getattr(exc, "status_code", None)
            detail = f"{type(exc).__name__}" + (f", HTTP {status}" if status else "")
            # `from None`: the original message may echo contract text.
            raise LLMError(f"LLM request failed ({detail}).") from None

        parsed = response.choices[0].message.parsed
        if parsed is None:
            raise LLMError("The model returned no structured output.")
        return parsed
