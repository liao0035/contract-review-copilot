# System Specification: Enterprise Contract Review Copilot

This describes the system as built. The [README](README.md) covers setup and
deployment.

## 1. Directory Structure

```text
contract-review-copilot/
├── CLAUDE.md
├── SPEC.md
├── README.md
├── PROGRESS.md                       # Public status
├── .github/workflows/                # Frontend deploy (Azure Static Web Apps)
├── sample_docs/testing/              # Git-ignored manual test files (fictitious)
├── backend/
│   ├── Dockerfile                    # Backend image for Azure Container Apps
│   ├── requirements.txt              # Installed into the Docker image
│   ├── pyproject.toml                # Dependencies and tooling for development
│   ├── data/                         # Bundled with the backend so the image can ship it
│   │   ├── corporate_policy.md       # Mock legal policy
│   │   └── sample_vendor_contract.txt
│   ├── scripts/run_demo.py           # Reviews the sample contract with a real model
│   ├── app/
│   │   ├── main.py                   # FastAPI entry point, CORS, error handlers
│   │   ├── routers/                  # Paths and limits only
│   │   ├── controllers/              # Request handling; calls the services
│   │   ├── core/                     # Settings, dependencies, HTTP errors, daily limit
│   │   ├── middleware/               # Upload resolution, body size limit, error handler
│   │   ├── models/responses.py       # {"data": ...} envelope and health model
│   │   ├── domain/                   # Pydantic models: documents, findings, approval
│   │   ├── ingestion/                # PDF/TXT parsing and normalisation; calls the redactor
│   │   ├── privacy/                  # Regex PII patterns and the redactor
│   │   ├── rag/policy_store.py       # ChromaDB policy loader and search
│   │   ├── llm/                      # OpenAI-compatible client, error kinds, fake model
│   │   └── agents/                   # LangGraph graph, nodes, citation checks, service
│   └── tests/                        # unit/ and integration/, pytest
└── frontend/
    ├── package.json
    └── src/
        ├── main.tsx
        ├── App.tsx                   # Session review list; shows one at a time; modals
        ├── styles/
        │   ├── variables.css         # Centralised CSS custom properties (:root)
        │   └── global.css            # Resets and severity colours
        ├── types/contract.ts         # TypeScript interfaces matching the API
        ├── types/review.ts           # One entry of the in-memory review list
        ├── util/
        │   ├── api.ts                # fetch, {data}/{error} envelope, error codes
        │   └── highlight.ts          # Page text -> highlight segments
        ├── components/               # Each with a same-named .module.css
        │   ├── Header.tsx            # Top bar with the PII Security Shield badge
        │   ├── ReviewDrawer.tsx      # Hamburger menu listing this session's reviews
        │   ├── ReviewListItem.tsx    # List row with delete button
        │   ├── ConfirmDialog.tsx     # Asks before deleting any review
        │   ├── NoticeDialog.tsx      # One-button modal (quota and daily-limit notices)
        │   ├── ReviewWorkspace.tsx   # One review: progress, failure or split screen
        │   ├── DocumentViewer.tsx    # Left panel: contract with clickable highlights
        │   ├── RiskDashboard.tsx     # Right panel: status, terms, findings
        │   ├── RiskCard.tsx
        │   ├── AnalysisProgress.tsx  # Waiting state
        │   └── ApprovalPanel.tsx     # HITL email editor, inline in the right panel
        └── test/                     # Test setup and fixtures (tests sit beside code)
```

## 2. Review Workflow

**Before the graph.** `ingest()` parses the PDF/TXT, normalises it and redacts
emails, phone numbers and account numbers (`[REDACTED_EMAIL]`,
`[REDACTED_PHONE]`, `[REDACTED_ACCOUNT]`), counting what it masked. Only the
redacted text and the counts enter the graph, so raw text is never in the
workflow state.

**The graph** is a LangGraph `StateGraph` with an `InMemorySaver` checkpointer
(reviews are lost on restart). The model proposes; code verifies.

1. **`clause_extractor`**: structured output with `vendor_name`,
   `payment_terms_days`, `liability_cap`, `termination_notice_days`,
   `governing_law`.
2. **`compliance_auditor`** (RAG): the prompt lists **every** policy; a ChromaDB
   search over the extracted terms only adds hints about which policies look
   related, so coverage never depends on retrieval. The model must give a verdict
   for every policy, so a skipped policy can be detected. Code then verifies each
   claim:
   - the quote must exist in the contract, and code sets the page number;
   - code sets severity from the policy rules;
   - a "missing clause" finding has no quote and no page (`null`) and needs a
     person to confirm it;
   - a claim that fails verification goes to `needs_review`, is shown to the
     reviewer and is never drafted into the email.
   - Each risk has `risk_id`, `severity` (`HIGH` | `MEDIUM` | `LOW`),
     `category`, `policy_reference`, `explanation`, `finding_type`,
     `exact_quote` and `page_number`.
3. **`negotiation_drafter`**: drafts a vendor email from the verified `HIGH` and
   `MEDIUM` risks. With none, the draft is a fixed "no high or medium risk
   issues" note and the model is not called.
4. **`dispatch_approval`**: the human gate. It calls `interrupt()`, so the graph
   pauses and the API returns `WAITING_FOR_APPROVAL`. It resumes only when the
   reviewer approves through the API, then records an audit certificate
   (`APPROVED_AND_LOGGED`). Nothing is actually sent.

## 3. REST API Endpoints (FastAPI)

Every success response is wrapped as `{"data": ...}` and every failure as
`{"error": {"message": "..."}}`. The fields listed below are the contents of
`data`.

- `GET /api/health` -> `{"status": "ok"}`.
- `POST /api/contracts/analyze` -> Accepts a PDF/TXT upload (10 MiB max), or the
  bundled demo contract via `?use_demo=true` (send one or the other). Runs the
  graph until the approval gate. Returns `thread_id`, `status:
  "WAITING_FOR_APPROVAL"`, `redacted_stats`, `sanitized_pages`,
  `extracted_terms`, `risks[]`, `needs_review[]` and `draft_email`.
- `POST /api/contracts/{thread_id}/approve` -> Accepts
  `{"approved_email_body": string, "reviewer_name": string}` (both non-empty).
  Resumes the graph and returns the audit certificate: `thread_id`, `status:
  "APPROVED_AND_LOGGED"`, `reviewer_name`, `approved_email_body`, `approved_at`,
  `risk_count`, `redaction_count`.
- `DELETE /api/contracts/{thread_id}` -> Forgets the stored review (its
  checkpoints in memory). Safe to repeat: an unknown id is not an error. Returns
  `{"data": null}`.

### Errors

| Status | When |
| ------ | ---- |
| 400 | Neither a file nor `use_demo`, or both |
| 404 | Unknown `thread_id` on approve |
| 409 | The review is not awaiting approval (already approved) |
| 413 | Upload over 10 MiB |
| 415 | Unsupported file type |
| 422 | File cannot be parsed, or invalid fields |
| 429 | A usage limit is reached (see the codes below) |
| 500 | Unexpected failure; the message is always `Internal server error.` |
| 502, 503 | The AI model failed, or its settings are missing |

When the AI model or a usage limit is the cause, `error` also has a `code` so the
frontend does not have to parse the message:

| `code` | Status | Meaning |
| ------ | ------ | ------- |
| `quota_exceeded` | 429 | The model provider's quota is used up. The rule that recognises this is a best guess, not checked against a real quota error |
| `daily_limit_reached` | 429 | Today's analyses are used up (`DAILY_ANALYSIS_LIMIT`; the day follows `DAILY_LIMIT_TIMEZONE`, default `America/Toronto`). Off when unset |
| `service_busy` | 503 | Timeout, connection failure, a 5xx, or an ordinary rate limit |
| `invalid_credentials` | 502 | The model key is invalid or expired |
| `llm_failed` | 502 | Any other model failure |

Messages and logs never contain contract text or the provider's own message.

## 4. Frontend Key Features

- **One-Click Demo Mode**: A prominent `"Load Sample Vendor Contract"` button in the header so recruiters and interviewers can test the full workflow in one click without a local PDF.
- **Interactive Citation Highlighting**: Clicking a Risk Card on the right smoothly scrolls the left Document Viewer to the `exact_quote` and pulses a CSS `@keyframes` highlight animation.
- **Security & Governance Banner**: A status bar showing `"PII Redaction Active: X sensitive entities masked before AI processing"`.
- **Review List**: A hamburger menu lists every review of the session with its status (analysing, awaiting approval, approved, failed). Only the selected review is shown; each keeps its unsaved edits. Held in memory only, so reloading the page clears it. Every deletion asks for confirmation (an unapproved review warns that its edits will be lost); deleting a finished review also tells the backend to forget it.
- **Human-in-the-Loop Gate**: An editable `<textarea>` pre-filled with `draft_email` and an `"Approve & Finalize Audit"` button (`var(--color-brand-primary)`) that locks the state once submitted.
- **Plain failure messages and limit notices**: Every model failure shows a message a reviewer can act on. When the response `code` is `quota_exceeded` or `daily_limit_reached`, a modal explains it ("Monthly API quota reached", "Daily analysis limit reached"); the failed entry still appears in the list.

## 5. Deployment

Frontend on Azure Static Web Apps (built by GitHub Actions); backend on Azure
Container Apps from the Docker image (one replica, scales to zero), pushed to
Azure Container Registry by hand. The model key is a Container App secret. See
the README for the diagram, the steps and the limits of the hosted version.
