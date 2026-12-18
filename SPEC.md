# System Specification: Enterprise Contract Review Copilot

## 1. Directory Structure

```text
contract-review-copilot/
├── CLAUDE.md
├── SPEC.md
├── README.md
├── sample_docs/testing/          # Git-ignored manual test files (fictitious)
├── backend/
│   ├── data/                     # Bundled with the backend so Azure can ship it
│   │   ├── corporate_policy.md   # Mock legal policy
│   │   └── sample_vendor_contract.txt
│   ├── requirements.txt          # Installed into the Docker image for Azure
│   ├── app/
│   │   ├── main.py               # FastAPI entry point & CORS
│   │   ├── models/schemas.py     # Pydantic models for API & Agent state
│   │   ├── services/
│   │   │   ├── pii_filter.py     # Regex PII redaction engine
│   │   │   ├── pdf_parser.py     # PyMuPDF text & page extractor
│   │   │   └── rag_store.py      # ChromaDB loader for corporate_policy.md
│   │   └── agents/
│   │       └── workflow.py       # LangGraph StateGraph & HITL interrupt
│   └── tests/
│       └── test_core.py          # Pytest unit tests
└── frontend/
    ├── package.json
    └── src/
        ├── main.tsx
        ├── App.tsx               # Session review list; shows one at a time
        ├── styles/
        │   ├── variables.css     # Centralized CSS Custom Properties (:root)
        │   └── global.css        # Resets & severity colours
        ├── types/contract.ts     # TypeScript interfaces matching the API
        ├── types/review.ts       # One entry of the in-memory review list
        ├── util/
        │   ├── api.ts            # fetch + {data}/{error} envelope
        │   └── highlight.ts      # Page text -> highlight segments
        ├── components/           # Each with a same-named .module.css
        │   ├── Header.tsx        # Top nav with PII Security Shield badge
        │   ├── ReviewDrawer.tsx  # Hamburger menu listing this session's reviews
        │   ├── ReviewListItem.tsx # List row with delete button
        │   ├── ConfirmDialog.tsx # Confirms deleting an unapproved review
        │   ├── ReviewWorkspace.tsx # One review: progress, failure or split screen
        │   ├── DocumentViewer.tsx # Left panel: contract with clickable highlights
        │   ├── RiskDashboard.tsx # Right panel: status, terms, findings
        │   ├── RiskCard.tsx
        │   ├── AnalysisProgress.tsx # Waiting state
        │   └── ApprovalPanel.tsx # HITL email editor, inline in the right panel
        └── test/                 # Test setup & fixtures (tests sit beside code)
```

## 2. Multi-Agent Workflow (LangGraph)

Implement a `StateGraph` with `MemorySaver` checkpointer to support Human-in-the-Loop (HITL) interruption:

1. **Node 1: `pii_sanitizer`**
   - Input: Raw document pages.
   - Action: Masks emails, phone numbers, SSN/SIN, and bank account numbers. Logs count of redacted items.
2. **Node 2: `clause_extractor`**
   - Action: Uses LLM Structured Outputs to extract key commercial terms (`vendor_name`, `payment_terms_days`, `liability_cap`, `termination_notice_days`, `governing_law`).
3. **Node 3: `compliance_auditor` (RAG)**
   - Action: Queries ChromaDB (`corporate_policy.md`) against extracted clauses. Identifies policy violations.
   - Output per risk: `risk_id`, `severity` (`HIGH` | `MEDIUM` | `LOW`), `category`, `policy_reference`, `explanation`, `exact_quote`, `page_number`.
4. **Node 4: `negotiation_drafter`**
   - Action: Drafts counter-proposal redlines and a professional vendor negotiation email addressing all `HIGH` and `MEDIUM` risks.
5. **HITL Interrupt (`interrupt_before=["dispatch_approval"]`)**
   - Workflow pauses after `negotiation_drafter` and returns status `WAITING_FOR_APPROVAL`.
6. **Node 5: `dispatch_approval`**
   - Triggered only after human approval via API. Marks contract audit as `APPROVED_AND_LOGGED` with timestamp.

## 3. REST API Endpoints (FastAPI)

Every success response is wrapped as `{"data": ...}` and every failure as `{"error": {"message": "..."}}`. When the AI model is the cause, `error` also has a `code`: `quota_exceeded` (HTTP 429, the usage quota is used up; the frontend opens a modal), `service_busy` (503), `invalid_credentials` (502) or `llm_failed` (502). When `DAILY_ANALYSIS_LIMIT` is set and today's analyses are used up, analysis returns 429 with code `daily_limit_reached` (the day follows `DAILY_LIMIT_TIMEZONE`, default `America/Toronto`). The fields listed below are the contents of `data`.

- `GET /api/health` -> Returns `{"status": "ok"}`.
- `POST /api/contracts/analyze` -> Accepts PDF/TXT upload (or triggers pre-loaded demo contract via `?use_demo=true`). Runs LangGraph until HITL interrupt. Returns `thread_id`, `redacted_stats`, `sanitized_pages`, `extracted_terms`, `risks[]`, `draft_email`, and `status: "WAITING_FOR_APPROVAL"`.
- `POST /api/contracts/{thread_id}/approve` -> Accepts `{"approved_email_body": string, "reviewer_name": string}`. Resumes LangGraph execution to completion and returns final audit certificate JSON.
- `DELETE /api/contracts/{thread_id}` -> Forgets the stored review (its checkpoints in memory). Safe to repeat: an unknown id is not an error. Returns `{"data": null}`.

## 4. Frontend Key Features

- **One-Click Demo Mode**: Include a prominent `"Load Sample Vendor Contract"` button in the header so recruiters/interviewers can test the full workflow in 1 click without needing a local PDF file.
- **Interactive Citation Highlighting**: Clicking a Risk Card on the right smoothly scrolls the Left Document Viewer to the `exact_quote` and pulses a CSS `@keyframes` highlight animation.
- **Security & Governance Banner**: Display a clear status bar showing `"PII Redaction Active: X sensitive entities masked before AI processing"`.
- **Review List**: A hamburger menu lists every review of the session with its status (analysing, awaiting approval, approved, failed). Only the selected review is shown; each keeps its unsaved edits. Held in memory only, so reloading the page clears it. A row is deleted with its button; unapproved reviews ask for confirmation.
- **Human-in-the-Loop Gate**: An editable `<textarea>` pre-filled with `draft_email` and an `"Approve & Finalize Audit"` button (`var(--color-brand-primary)`) that locks the state once submitted.
