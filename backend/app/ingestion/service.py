"""The single entry point from an uploaded file to LLM-safe text."""

import threading
from collections import Counter

from app.domain.documents import Page, RedactionStats, SanitizedDocument
from app.ingestion.normalize import normalize_text
from app.ingestion.parsers import parse_document
from app.privacy.redactor import redact

# PyMuPDF does not support multithreaded use, and the API parses in a thread pool.
_parse_lock = threading.Lock()


def ingest(filename: str, data: bytes) -> SanitizedDocument:
    """Parse, normalize and redact. Raises `IngestionError` on bad input."""
    with _parse_lock:
        raw = parse_document(filename, data)

    totals: Counter[str] = Counter()
    pages = []
    for page in raw.pages:
        result = redact(normalize_text(page.text))
        totals.update(result.stats.model_dump(exclude={"total"}))
        pages.append(Page(page_number=page.page_number, text=result.text))

    return SanitizedDocument(
        # Filenames can carry PII too; not counted as document content.
        filename=redact(normalize_text(raw.filename)).text,
        pages=tuple(pages),
        stats=RedactionStats(**totals),
    )
