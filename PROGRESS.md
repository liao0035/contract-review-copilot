# Project status

Last updated: 2026-12-18. The deadline was 2026-12-18 (originally 12-16).

All five phases are done and the app is deployed. This page is the current state
only; the [README](README.md) explains the product and the deployment.

## Phases

| Phase | Scope | Status | Commit |
| ----- | ----- | ------ | ------ |
| 1 | PDF/TXT parsing, PII redaction, unit tests | Done | `b48ccca` |
| 2 | AI review workflow (LangGraph, ChromaDB, an OpenAI-compatible model) | Done | `6ea5aa5` |
| 3 | FastAPI endpoints | Done | `9e86fe6` |
| 4 | Web UI (React, vanilla CSS) | Done | `4b920f0` |
| 5 | Azure deployment (backend as a Docker image), README | Done | `bc8bb12` |

Automated tests: 132 backend and 27 frontend, all passing. They use a fake model,
so they need no API key and cost nothing.

## What is still open

- The rule that recognises "the model quota is used up" is a best guess. It has
  not been checked against a real quota error from the provider's
  OpenAI-compatible endpoint. Every model failure is logged with its status and
  error type, so the first real case can confirm or correct the rule.
- The daily analysis cap is covered by tests, but it has not been run to its
  limit on the hosted version.
- Optional: a pipeline for the backend. It is deployed by hand today (see the
  README).

## How to run

In `backend/`:

```bash
.venv/bin/pytest                         # run the tests
.venv/bin/python -m scripts.run_demo     # review the sample contract with a real model
.venv/bin/uvicorn app.main:app --reload  # start the API (docs at /docs)
```

In `frontend/` (start the API first):

```bash
npm run dev    # http://localhost:5173 (use localhost: CORS allows only that origin)
npm test       # run the tests
npm run build  # type check and build
```

The model settings go in `backend/.env`, which git ignores. The project uses
Python 3.12; ChromaDB's dependencies do not install on the newest system Python.

## Key decisions

| Decision | Why |
| -------- | --- |
| PII is redacted before anything enters the AI workflow | The workflow state never holds the original text |
| The provider is chosen only by the three `LLM_` variables in `.env`; no default in code | `.env` and `config.py` cannot disagree; the health check works without them, and a missing value is reported when the model is first used (503) |
| The OpenAI SDK is called directly, not through LangChain | One less layer that can break |
| Human approval uses `interrupt()`, not `interrupt_before` | The LangGraph docs file the latter under debugging |
| Severity, page numbers and whether a quote is real are decided by code | The model does not get to decide them |
| The model must answer for every policy | A policy it skipped can then be detected |
| The contract is treated as a domestic (Canadian) vendor contract | So policy 1.2 (currency and tax) applies; this is an assumption |
| Routers and controllers are separate | Matches the layering in my style guide |
| Every response is `{"data": ...}` or `{"error": {"message": ...}}`; model failures add an error `code` | The frontend can tell a quota problem from an ordinary failure without parsing text |
| Uploads are capped at 10 MiB (413 above) | Bounds memory use |
| PDF parsing is serialised with a lock | PyMuPDF is not thread-safe |
| The frontend uses plain `fetch`, with no router or state library | One screen, a few requests |
| The approval panel sits in the right column, not a pop-up | The reviewer can edit the email while reading the risks |
| Styling uses CSS Modules | Required by the project rules and my style guide |
| A menu lists this session's reviews; the main view shows one | Avoids mixing old and new results without losing unsaved edits |
| The review list lives in memory and clears on reload | Contract text is never written to the browser |
| Deleting a review also tells the backend (`DELETE /api/contracts/{thread_id}`); a failure does not block the UI | Contract text need not stay in backend memory; the call is safe to repeat |
| Every delete asks for confirmation | Prevents accidents; all entry points share one dialog |
| Review state stays in memory (`InMemorySaver`) | No database is needed for this project; the cost is that state is lost on restart |
| Frontend on Azure Static Web Apps, backend on Azure Container Apps, both from GitHub | A reviewer needs only a browser. Azure's source build did not work for this project, so the backend uses a Dockerfile |
| The backend runs one replica and may scale to zero | State is in memory; idle cost is zero, at the price of a cold start |
| The model key is a Container App secret, never in the image or the repo | `.dockerignore` keeps `.env` out of the image |
| A daily analysis cap (default off, 10 on the hosted version) and a dedicated, budget-limited model key | Every analysis costs real money and the demo URL is public |
| Risk colours are used for borders and backgrounds only; text stays dark | The specified medium and low colours have too little contrast on light backgrounds |

## Latest real runs

The sample contract has 7 policies, and every one of them produced a finding
(9 risks in total; policies 1.2 and 4.1 produced two each, and 3 of the risks
are missing-clause findings). With Claude (`claude-sonnet-5-5`) an analysis
takes about 20 to 60 seconds. The model's output varies between runs. In one
run the drafted email wrote the annual fee as "$120,000 CAD" and asked the
reviewer to confirm the amount.

## Known issues and limits

- Clauses the AI proposes are **not verified**. In one run the fee amount was
  dropped, so a person must read every draft.
- PII redaction is regex-based. It does **not** redact personal names,
  addresses, or forms like `name [at] domain`.
- A "missing clause" risk cannot be verified by quotation.
- Scanned documents are not supported (no OCR).
- Review state is in memory: it is lost on restart, and on the hosted version
  whenever the backend scales to zero. Run a single process or replica.
- PyMuPDF is dual-licensed (AGPL or commercial), which matters if the project is
  ever distributed.
- Claude is reached through its OpenAI-compatible endpoint, which the provider
  describes as meant for testing and comparison rather than production.

Rules for test files: generated files for manual testing go in
`sample_docs/testing/` and use fictitious data only.
