"""Applies the PII rules to text and counts what was masked."""

import re
from collections import Counter
from dataclasses import dataclass

from app.domain.documents import RedactionStats
from app.privacy.patterns import RULES, PiiRule


@dataclass(frozen=True)
class RedactionResult:
    text: str
    stats: RedactionStats


def _replacement(match: re.Match[str], rule: PiiRule) -> str:
    if "value" not in match.re.groupindex:
        return rule.placeholder
    whole = match.group(0)
    start, end = (i - match.start() for i in match.span("value"))
    return whole[:start] + rule.placeholder + whole[end:]


def redact(text: str) -> RedactionResult:
    """Mask PII. Pass normalized text (see `app.ingestion.normalize`)."""
    counts: Counter[str] = Counter()
    for rule in RULES:
        text, found = rule.pattern.subn(lambda m: _replacement(m, rule), text)
        counts[rule.kind] += found
    return RedactionResult(text=text, stats=RedactionStats(**counts))
