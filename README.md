# Enterprise Contract & Procurement Review Copilot

AI-assisted compliance and risk review of vendor contracts, with PII redaction
before any model call and a mandatory human approval gate.

**Live demo:** https://white-rock-08fc2830f.6.azurestaticapps.net — click
"Load sample" to review a fictitious vendor contract. Each analysis calls a
paid model, so the demo allows 10 analyses per day (Eastern Time) and a
monthly budget; if a limit is reached the page says so. The first request after
a quiet period can take a minute or two while the backend starts. Use only
fictitious documents.

**Status:** Deployed to Azure (frontend on Static Web Apps, backend on Container
Apps). Automated tests use a fake model; the sample contract was also checked
manually against Claude and, earlier, Gemini. Model output varies between runs.
See [Azure deployment](#azure-deployment) for what to expect from the hosted
version.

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
when the AI model is the cause, or `daily_limit_reached` when the optional
daily cap is used up (see below). Analysis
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

## Azure deployment

```mermaid
flowchart LR
    B[Browser] -->|loads the app| S["Azure Static Web Apps<br/>React build"]
    B -->|HTTPS + CORS| C["Azure Container Apps<br/>FastAPI, one replica,<br/>scales to zero"]
    C -->|OpenAI-compatible HTTPS| L[Claude API]
    R[Azure Container Registry] -->|image| C
    G[GitHub push to main] -->|GitHub Actions| S
```

| Part | Where | How it gets there |
|---|---|---|
| Frontend | Static Web Apps (Free) | GitHub Actions workflow in `.github/workflows/`; it sets `VITE_API_BASE_URL` at build time (Vite inlines it, so it is a public URL, not a secret) |
| Backend | Container Apps (Consumption), image in Container Registry | **Manual**: build and push the image, then point the app at it (below) |

Azure's source-build route (no Dockerfile) did not work for this project:
buildpacks did not detect Python and ACR Tasks is blocked on a free
subscription. The backend therefore has a `backend/Dockerfile`. Docker is
needed only on the machine that deploys, never to use the site.

```bash
cd backend
docker build --platform linux/amd64 -t <registry>.azurecr.io/ca-contract-api:<tag> .
az acr login --name <registry>
docker push <registry>.azurecr.io/ca-contract-api:<tag>
az containerapp update --name ca-contract-api --resource-group <group> \
  --image <registry>.azurecr.io/ca-contract-api:<tag>
```

Backend configuration lives on the Container App, not in the image
(`.dockerignore` keeps `.env` out):

- `LLM_API_KEY` is a Container App **secret**; the environment variable only
  references it (`secretref:`). To rotate a key, set the secret again and
  restart the revision.
- `LLM_BASE_URL` and `LLM_MODEL` are plain environment variables.
- `CORS_ORIGINS` is a JSON array holding the frontend's origin, for example
  `["https://<your-site>.azurestaticapps.net"]`.
- `DAILY_ANALYSIS_LIMIT` (optional) caps analyses per day across all users;
  unset means no cap. The day follows `DAILY_LIMIT_TIMEZONE` (default
  `America/Toronto`). The count is in memory, so it resets when the backend
  restarts: it guards against runaway use, it is not an exact quota.

### What to expect from the hosted version

- **Scale to zero.** After idle time the backend stops. The next request waits
  for a cold start (about 25 seconds for the health check when measured; the
  first analysis after it is slower because the local embedding model is loaded
  again).
- **Reviews do not survive idle time.** State is in memory and the app runs one
  replica, so a review waiting for approval disappears when the backend stops.
- **Each analysis costs real money** (roughly $0.05 with the current model). The
  key belongs to a dedicated workspace with a monthly spend limit and an
  expiry date. When the limit is reached the UI opens a "Monthly API quota
  reached" modal (or "Daily analysis limit reached" for the daily cap); when the key expires the review fails with a message saying
  the key is invalid. The rule that recognises "quota used up" is a best guess
  that has not been checked against a real quota error (see `PROGRESS.md`).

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
- Review state is held in memory and is lost on restart, and on the hosted
  version whenever the backend scales to zero.
- The backend is deployed by hand; there is no pipeline for it.
- Claude is reached through its OpenAI-compatible endpoint, which Anthropic
  describes as meant for testing and comparison rather than production.
- PyMuPDF is dual-licensed (AGPL or commercial).
