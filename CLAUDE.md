# Project Context & Instructions for Claude Code

## 1. Project Overview

You are building **Enterprise Contract & Procurement Review Copilot**, an AI-powered compliance and risk assessment platform tailored for enterprise Procurement and Legal teams (specifically targeting financial institution standards like TD Bank).

- **Target Deadline**: December 18, 2026 (8-day sprint).
- **Core Value Proposition**: Multi-agent orchestration (LangGraph), zero-hallucination source citations, automatic PII redaction, and mandatory Human-in-the-Loop (HITL) approval gates.

## 2. Strict Tech Stack

- **Frontend**: React 18+, Vite, TypeScript, **Vanilla CSS (CSS Custom Properties / CSS Modules)**, Lucide React (icons). **DO NOT use Tailwind CSS, Bootstrap, or Material UI.**
- **Backend**: Python 3.11+, FastAPI, Pydantic v2, PyMuPDF (`fitz`) for PDF extraction.
- **AI Orchestration & RAG**: LangGraph (`StateGraph`), LangChain, OpenAI / Azure OpenAI SDK, ChromaDB (local persistent mode).
- **Testing & Deployment**: `pytest` (backend), Azure Container Apps (backend) + Azure Static Web Apps (frontend), both deployed from the GitHub repo with GitHub Actions. The frontend deploys from GitHub Actions; the backend is a Docker image (`backend/Dockerfile`) built on the deployer's machine and pushed to Azure Container Registry, because Azure's source build did not work for this project. Docker is needed only for the deployer.

## 3. UI/UX & Design System (Vanilla CSS Variables)

Strictly define and use CSS Custom Properties in `frontend/src/styles/variables.css` for an enterprise banking aesthetic:

- **Theme**: Clean Light Mode with high-contrast institutional accents (Inspired by TD Bank).
- **CSS Variables (`:root`)**:

  ```css
  :root {
    /* Brand & Primary Actions */
    --color-brand-primary: #008a00;
    --color-brand-hover: #006b00;
    --color-brand-light: #e6f4e6;

    /* Neutrals & Surfaces */
    --bg-canvas: #f8fafc;
    --bg-surface: #ffffff;
    --border-subtle: #e2e8f0;
    --border-strong: #cbd5e1;

    /* Typography */
    --text-primary: #0f172a;
    --text-secondary: #334155;
    --text-muted: #64748b;
    --font-sans:
      "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    --font-mono: "JetBrains Mono", "Fira Code", monospace;

    /* Risk Indicators */
    --risk-high-bg: #fef2f2;
    --risk-high-text: #dc2626;
    --risk-high-border: #fecaca;

    --risk-med-bg: #fffbeb;
    --risk-med-text: #d97706;
    --risk-med-border: #fde68a;

    --risk-low-bg: #f0fdf4;
    --risk-low-text: #16a34a;
    --risk-low-border: #bbf7d0;

    /* Elevation & Radii */
    --radius-sm: 4px;
    --radius-md: 8px;
    --radius-lg: 12px;
    --shadow-card:
      0 1px 3px rgba(15, 23, 42, 0.08), 0 1px 2px rgba(15, 23, 42, 0.04);
  }
  ```

- **Layout**: Use standard CSS Flexbox / CSS Grid for a split-screen Copilot workspace (`50%` Left: Contract Document Viewer with risk highlights | `50%` Right: AI Agent Reasoning, Risk Cards, & HITL Approval Panel).

## 4. Engineering Standards & Guardrails

- **NO Over-Engineering**: Do NOT build user authentication/login flows, complex relational databases (PostgreSQL), or payment systems. Use an in-memory/SQLite state store for LangGraph checkpoints.
- **Zero-Hallucination Grounding**: Every risk flagged by the Compliance Agent MUST include an exact quote (`exact_quote`) and page number (`page_number`) from the uploaded contract so the frontend can highlight it.
- **PII Security First**: All extracted text must pass through a regex-based PII Redaction filter (`[REDACTED_EMAIL]`, `[REDACTED_PHONE]`, `[REDACTED_ACCOUNT]`) BEFORE being sent to any LLM.
- **Quality & Testing**: Write unit tests in `backend/tests/` using `pytest` covering PII redaction, API validation, and mock agent execution. Always run `pytest` after modifying backend logic.
- **Test Files**: Put generated testing files (contracts, PDFs for manual testing) in `sample_docs/testing/`. Use fictitious data only. The folder is git-ignored for now.
- **Documentation**: Maintain a clean `README.md` with a Mermaid architecture diagram.

## 5. Execution Workflow

1. Always enter **Plan Mode** first when starting a new phase.
2. Build in vertical slices: Backend PII + PDF Parser -> LangGraph Agents + ChromaDB -> FastAPI Endpoints -> React Split-Screen UI (with Vanilla CSS) -> Tests & Azure deployment.
3. Ask for confirmation before running destructive commands or installing heavy dependencies.
4. Read `PROGRESS.local.md` and `PROGRESS.md` before starting work. There are two status files, and the split matters because `PROGRESS.md` is committed and public:
   - `PROGRESS.md` is the **public** status, written in **English** for people reading the repo: stage overview, how to run, key decisions, known limitations. Keep out of it: remaining balance or spend, key expiry dates, Azure resource, registry and revision names, workspace IDs, and personal to-dos.
   - `PROGRESS.local.md` is the **private** to-do list, in Traditional Chinese and git-ignored: next steps, quota, key expiry, cloud cleanup, and operational detail.
   After finishing a phase or making a significant decision, update them. Each holds the current state only.
5. At the end of every step that changes something (code, docs, config, commit, test result or decision), update `WORKLOG.md` and `PROGRESS.local.md` before replying, without being asked, and say that you did. Update `PROGRESS.md` too when the change is something the public status describes (stage, decision, limitation, test count). A pure question and answer needs no entry.
6. Record what was done each day in `WORKLOG.md` (in Traditional Chinese), under a `## YYYY-MM-DD` heading with the newest date on top. Do not add daily logs to either `PROGRESS` file.
