"""Regex rules for PII detection, in the order they must be applied.

Most specific first: a broad rule running early could consume part of a longer
identifier and leave the rest exposed. If a pattern defines a `value` group,
only that group is replaced, so surrounding labels stay readable.
"""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class PiiRule:
    kind: str  # field name on RedactionStats
    pattern: re.Pattern[str]

    @property
    def placeholder(self) -> str:
        return f"[REDACTED_{self.kind.upper()}]"


def _rule(kind: str, pattern: str, flags: int = 0) -> PiiRule:
    return PiiRule(kind, re.compile(pattern, flags | re.VERBOSE))


_EMAIL = _rule(
    "email",
    r"[\w.%+-]+ @ \n? [\w-]+ (?:\.[\w-]+)* \.[A-Za-z]{2,}",
)

_ACCOUNT_RULES = (
    # Bank-prefixed reference, e.g. TD-99482710-883
    _rule("account", r"\b (?:TD|RBC|BMO|CIBC|BNS) [\ -] \d{5,} (?:[\ -]\d+)* \b"),
    # Payment card, four groups of four
    _rule("account", r"\b \d{4} ([\ -]) \d{4} \1 \d{4} \1 \d{4} \b"),
    # IBAN
    _rule("account", r"\b [A-Z]{2}\d{2} (?:\ ?[A-Z0-9]{4}){2,7} (?:\ ?[A-Z0-9]{1,3})? \b"),
    # Canadian transit-institution-account
    _rule("account", r"\b \d{5}-\d{3}-\d{5,12} \b"),
    # Number following a banking keyword
    _rule(
        "account",
        r"""
        \b (?:account|acct|a/c|routing|transit) \b
        (?:\s* (?:number\b|num\b|no\b\.?|\#))?
        (?:\s* \( [^)\n]{0,20} \))?          # e.g. "(CAD)"
        (?:\s+ is\b)?
        [\s:#=.-]*
        (?P<value>
            (?:(?-i:[A-Z]{2,4}) [\ -])?      # uppercase prefix, e.g. "ABC-"
            \d (?:[\ -]?\d){4,30}
        ) \b
        """,
        re.IGNORECASE,
    ),
    # Very long bare digit runs (12+ so that 1-NNN-NNN-NNNN stays a phone)
    _rule("account", r"(?<![\w$]) \d{12,} \b"),
)

_ID_LABEL_TAIL = r"(?:\s* (?:number\b|no\b\.?|\#))? [\s:#=.-]*"

_SIN_RULES = (
    _rule(
        "sin",
        rf"""
        \b (?:SIN|Social\s+Insurance) \b {_ID_LABEL_TAIL}
        (?P<value> \d{{3}}[\ -]?\d{{3}}[\ -]?\d{{3}}) \b
        """,
        re.IGNORECASE,
    ),
    # Unlabelled 3-3-3, unless a currency code marks it as an amount
    _rule(
        "sin",
        r"""
        (?<![\w$-]) (?<!CAD\ ) (?<!USD\ )
        \d{3}([\ -])\d{3}\1\d{3}
        (?!\w|-\d|\ (?:CAD|USD)\b)
        """,
    ),
)

_SSN_RULES = (
    _rule(
        "ssn",
        rf"""
        \b (?:SSN|Social\s+Security) \b {_ID_LABEL_TAIL}
        (?P<value> \d{{3}}[\ -]?\d{{2}}[\ -]?\d{{4}}) \b
        """,
        re.IGNORECASE,
    ),
    _rule("ssn", r"(?<![\w$-]) \d{3}-\d{2}-\d{4} (?![\w]|-\d)"),
)

_EXTENSION = r"(?:\s* (?:ext\.?|extension|x) \s* \d{1,6})?"

_PHONE_RULES = (
    # International with explicit country code (non-North American)
    _rule(
        "phone",
        rf"(?<![\w$]) \+ [2-9]\d{{0,2}} (?:[\s.-]?\d{{1,5}}){{2,5}} {_EXTENSION} (?!\w)",
        re.IGNORECASE,
    ),
    # North American
    _rule(
        "phone",
        rf"""
        (?<![\w$]) (?<!\d[,.-])
        (?:\+?1 [\s.-]{{0,2}})?
        (?:\(\d{{3}}\) | \d{{3}})
        [\s./-]{{0,3}} \d{{3}} [\s.-]{{0,3}} \d{{4}}
        {_EXTENSION}
        (?!\w)
        """,
        re.IGNORECASE,
    ),
)

RULES: tuple[PiiRule, ...] = (
    _EMAIL,
    *_ACCOUNT_RULES,
    *_SIN_RULES,
    *_SSN_RULES,
    *_PHONE_RULES,
)
