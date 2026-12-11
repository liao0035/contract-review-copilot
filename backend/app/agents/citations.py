"""Verifies that a quoted passage really exists in the contract."""

import re
from dataclasses import dataclass

from app.domain.documents import Page
from app.ingestion.normalize import normalize_text

# Shorter fragments match almost anywhere and prove nothing.
_MIN_QUOTE_CHARS = 12
_QUOTE_CLASSES = {'"': '["“”]', "'": "['‘’]"}
_CURLY_TO_STRAIGHT = str.maketrans("“”‘’", "\"\"''")


@dataclass(frozen=True)
class QuoteMatch:
    page_number: int
    text: str  # as it appears in the page, so the UI can highlight it


def _pattern(quote: str) -> re.Pattern[str]:
    words = []
    for word in quote.split():
        words.append("".join(_QUOTE_CLASSES.get(c, re.escape(c)) for c in word))
    return re.compile(r"\s+".join(words))


def locate_quote(quote: str | None, pages: tuple[Page, ...]) -> QuoteMatch | None:
    """Match ignoring line wrapping and quote style; wording must be exact."""
    cleaned = normalize_text(quote or "").translate(_CURLY_TO_STRAIGHT).strip()
    if len(cleaned) < _MIN_QUOTE_CHARS:
        return None

    pattern = _pattern(cleaned)
    for page in pages:
        if found := pattern.search(page.text):
            return QuoteMatch(page.page_number, found.group(0))
    return None
