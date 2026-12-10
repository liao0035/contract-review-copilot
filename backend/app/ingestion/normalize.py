"""Canonicalizes extracted text so look-alike characters cannot hide PII."""

import re
import unicodedata

_DASHES = str.maketrans(dict.fromkeys("‐‑‒–—―−", "-"))
_HORIZONTAL_SPACE = re.compile(r"[^\S\n]+")


def normalize_text(text: str) -> str:
    """NFKC, drop invisible format characters, unify dashes and spaces.

    Line breaks are preserved so clauses keep their structure.
    """
    text = unicodedata.normalize("NFKC", text)
    # Category Cf covers zero-width spaces, soft hyphens, BOM and bidi marks.
    text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    text = text.replace("\r\n", "\n").replace("\r", "\n").translate(_DASHES)
    return _HORIZONTAL_SPACE.sub(" ", text)
