"""Core document models. Framework-agnostic: no FastAPI, no LangChain."""

from pydantic import BaseModel, ConfigDict, Field, computed_field


class _Frozen(BaseModel):
    # hide_input_in_errors keeps contract text out of validation tracebacks.
    model_config = ConfigDict(frozen=True, hide_input_in_errors=True)


class Page(_Frozen):
    page_number: int = Field(ge=1)
    text: str


class RawDocument(_Frozen):
    """Parsed but NOT yet redacted. Must never reach an LLM or a state store."""

    filename: str = Field(repr=False)
    pages: tuple[Page, ...] = Field(repr=False)


class RedactionStats(_Frozen):
    """Counts only. The original values are never retained."""

    email: int = 0
    phone: int = 0
    account: int = 0
    sin: int = 0
    ssn: int = 0

    @computed_field
    @property
    def total(self) -> int:
        return self.email + self.phone + self.account + self.sin + self.ssn


class SanitizedDocument(_Frozen):
    """The only document type downstream (LLM-facing) code may accept.

    Build it through `app.ingestion.service.ingest`.
    """

    filename: str
    pages: tuple[Page, ...]
    stats: RedactionStats
