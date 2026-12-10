import pytest

from app.ingestion.normalize import normalize_text
from app.privacy.redactor import redact


@pytest.mark.parametrize(
    "text",
    [
        "s.jenkins@apexcloud-demo.ca",
        "First.Last+legal@sub.example.co.uk",
        "s.jenkins@\napexcloud-demo.ca",
    ],
)
def test_redacts_email(text):
    result = redact(f"Email: {text} end")

    assert result.text == "Email: [REDACTED_EMAIL] end"
    assert result.stats.email == 1


@pytest.mark.parametrize(
    "phone",
    [
        "(416) 555-0198",
        "416-555-0198",
        "416.555.0198",
        "416 555 0198",
        "4165550198",
        "+1 (416) 555-0198",
        "1-800-555-0198",
        "(416) 555-0198 ext. 42",
        "(416)\n555-0198",
        "+44 20 7946 0958",
        "416/555-0198",
    ],
)
def test_redacts_phone(phone):
    result = redact(f"Phone: {phone}.")

    assert result.text == "Phone: [REDACTED_PHONE]."
    assert result.stats.phone == 1


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Wire to TD-99482710-883 today", "Wire to [REDACTED_ACCOUNT] today"),
        ("Account: 1234567", "Account: [REDACTED_ACCOUNT]"),
        ("Account Number: 0012-3456-789", "Account Number: [REDACTED_ACCOUNT]"),
        ("acct # 99482710", "acct # [REDACTED_ACCOUNT]"),
        ("Routing No. 021000021", "Routing No. [REDACTED_ACCOUNT]"),
        ("Transit: 12345", "Transit: [REDACTED_ACCOUNT]"),
        ("Pay 00012-004-1234567 now", "Pay [REDACTED_ACCOUNT] now"),
        ("IBAN GB82 WEST 1234 5698 7654 32.", "IBAN [REDACTED_ACCOUNT]."),
        ("Ref 123456789012345", "Ref [REDACTED_ACCOUNT]"),
        ("Account Number is 1234567", "Account Number is [REDACTED_ACCOUNT]"),
        ("Account No: TD 99482710 883", "Account No: [REDACTED_ACCOUNT]"),
        ("Bank Account (CAD): 1234567", "Bank Account (CAD): [REDACTED_ACCOUNT]"),
        ("Account: ABC-1234567", "Account: [REDACTED_ACCOUNT]"),
        ("card 4111 1111 1111 1111", "card [REDACTED_ACCOUNT]"),
    ],
)
def test_redacts_account(text, expected):
    result = redact(text)

    assert result.text == expected
    assert result.stats.account == 1


@pytest.mark.parametrize(
    "text, expected, kind",
    [
        ("SIN 046 454 286", "SIN [REDACTED_SIN]", "sin"),
        ("ID 046-454-286", "ID [REDACTED_SIN]", "sin"),
        ("SIN: 046454286", "SIN: [REDACTED_SIN]", "sin"),
        ("ID 123-45-6789", "ID [REDACTED_SSN]", "ssn"),
        ("SSN: 123456789", "SSN: [REDACTED_SSN]", "ssn"),
    ],
)
def test_redacts_sin_and_ssn(text, expected, kind):
    result = redact(text)

    assert result.text == expected
    assert getattr(result.stats, kind) == 1


@pytest.mark.parametrize(
    "text",
    [
        "an annual subscription fee of $120,000 USD",
        "($10,000 USD)",
        "a flat amount of $1500000000",
        "fees of 100 000 000 CAD",
        "fees of CAD 100 000 000",
        "as of December 1, 2026",
        "effective 2026-12-01 through 2028-11-30",
        "within fifteen (15) days of invoice date (Net 15)",
        "ninety (90) days prior to the end",
        "a 5% monthly penalty",
        "Policy 4.1 and Section 12.3.4",
        "the Client's account manager will respond within 24 hours",
    ],
)
def test_keeps_commercial_terms(text):
    result = redact(text)

    assert result.text == text
    assert result.stats.total == 0


def test_counts_multiple_entities():
    result = redact("a@b.ca, c@d.ca, 416-555-0198")

    assert (result.stats.email, result.stats.phone, result.stats.total) == (2, 1, 3)


def test_redaction_is_idempotent():
    once = redact("a@b.ca 416-555-0198 TD-99482710-883 SIN 046 454 286")
    twice = redact(once.text)

    assert twice.text == once.text
    assert twice.stats.total == 0


@pytest.mark.parametrize(
    "disguised",
    [
        "s.jenkins\u200b@apexcloud\u00ad-demo.ca",  # zero-width space, soft hyphen
        "ｓ.jenkins＠apexcloud-demo.ca",  # full-width characters
    ],
)
def test_normalization_defeats_disguised_pii(disguised):
    assert redact(normalize_text(disguised)).text == "[REDACTED_EMAIL]"


def test_normalization_unifies_spaces_and_dashes_but_keeps_lines():
    assert normalize_text("416–555–0198   x\r\ny") == "416-555-0198 x\ny"
