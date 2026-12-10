# Enterprise Contract & Procurement Review Copilot

AI-assisted compliance and risk review of vendor contracts, with PII redaction
before any model call and a mandatory human approval gate.

**Status:** Phase 1 complete (PDF/TXT parsing and PII redaction).

## Backend setup

Requires Python 3.11 to 3.14.

```bash
cd backend
python3.12 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/pytest
```

## PII boundary

`app.ingestion.service.ingest()` parses, normalizes and redacts a file, and
returns a `SanitizedDocument` holding redacted text and counts only. Redaction
runs before the agent workflow, so raw text never enters workflow state.

## Known limitations

Redaction is regex-based and is not a complete PII guarantee.

- Personal names and street addresses are **not** redacted.
- Obfuscated values (for example `name [at] domain`) are not detected.
- Account numbers without a recognised format or banking keyword may be missed.
- A value split across two pages is not detected.
- Long numeric references can be over-redacted.
- No OCR: scanned pages are rejected.
