# Enterprise Contract & Procurement Review Copilot

AI-assisted compliance and risk review of vendor contracts, with PII redaction
before any model call and a mandatory human approval gate.

**Status:** Phase 4 complete (web UI). Automated tests use a fake model; the
sample contract was also checked manually against Gemini. Model output varies
between runs. Not deployed yet.

## Workflow

```mermaid
flowchart LR
    U[PDF / TXT] --> I[Parse + redact PII]
    I --> E[Clause extractor]
    E --> A[Compliance auditor]
    P[(Policies in ChromaDB)] --> A
    A --> D[Negotiation drafter]
    D --> H{{Human approval}}
    H --> L[Audit record]
```

The model proposes findings; code verifies them. Quotes must exist in the
contract, page numbers and severity are set by code, and unverifiable claims go
to a separate "needs review" list that is never drafted into the email.

## Backend setup

Requires Python 3.11 to 3.14.

```bash
cd backend
python3.12 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/pytest
```

## Run a live review

Copy `.env.example` to `.env` in `backend/` and fill in `LLM_API_KEY`,
`LLM_BASE_URL` and `LLM_MODEL` (all from the same provider), then:

```bash
.venv/bin/python -m scripts.run_demo
```

Any OpenAI-compatible endpoint works; there is no built-in default provider, so
`.env` is the only place to change it (`.env.example` lists Gemini and Claude
values). Content sent on Gemini's free tier may be used by Google to improve its
products, so use only the fictitious sample documents. The first run downloads a
local embedding model.

## Run the API

With the same `.env` in place, from `backend/`:

```bash
.venv/bin/uvicorn app.main:app --reload
```

Interactive docs are served at `http://127.0.0.1:8000/docs`.

| Endpoint | Input |
|---|---|
| `GET /api/health` | none |
| `POST /api/contracts/analyze` | multipart `file` (PDF/TXT, 10 MiB max), or `?use_demo=true` |
| `POST /api/contracts/{thread_id}/approve` | JSON `approved_email_body`, `reviewer_name` |
| `DELETE /api/contracts/{thread_id}` | none; forgets the stored review, safe to repeat |

Success is `{"data": ...}`; failure is `{"error": {"message": "..."}}`, plus a
`code` (`quota_exceeded`, `service_busy`, `invalid_credentials`, `llm_failed`)
when the AI model is the cause. Analysis
waits for several model calls and can take around a minute. Run a single server
process: pending reviews live in its memory.

## Web UI

Requires Node 20.19+ or 22.12+. With the API running, from `frontend/`:

```bash
npm install
npm run dev     # http://localhost:5173
npm test
npm run build
```

Open it at `localhost`, not `127.0.0.1`: the API's CORS setting allows only that
origin. Set `VITE_API_BASE_URL` (see `.env.example`) to use another API address;
a production build needs it.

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
- A "missing clause" finding cannot be verified by quotation; a reviewer must
  confirm it.
- A verified quote proves the text exists, not that the model read it correctly.
- Review state is held in memory and is lost on restart.
