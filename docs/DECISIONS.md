# Architecture & Engineering Decisions

This file records design defaults and trade-offs made during the conversion from the DAGR Packs repository (`dagr-packs`) into the **AI-Powered Business Analytics and Predictive Workflow Automation Platform**.

## 1. Repository Root & Layout
- **Decision:** Use `c:\Users\Teja\D.A.G.R\dagr-packs` as the active monorepo root, reorganizing backend code into `backend/app/` and renaming `sample-website/` to `frontend/`.
- **Rationale:** `dagr-packs` held all active source code, dependencies, git history, and frontend tooling (while the sibling `D.A.G.R/` directory contained only an empty initial commit).

## 2. Database & Checkpointer Backend
- **Decision:** Support **PostgreSQL** via `DATABASE_URL` (`postgresql+psycopg://...`) as primary production target (used in `docker-compose.yml`), with **SQLite** (`sqlite:///./storage/analytics.db`) as the default local-dev and test switch. Use `langgraph-checkpoint-sqlite` (`SqliteSaver`) for local LangGraph checkpointing (with Postgres-compatible serialization and thread IDs).
- **Rationale:** Matches Section 3 Phase 1 requirement ("SQLAlchemy 2 with PostgreSQL (SQLite allowed for local dev via env switch)") and ensures `pytest` and local dev run immediately with zero external service setup.

## 3. Password Hashing & JWT
- **Decision:** Use `bcrypt` directly (version 5.0.0 installed) + `PyJWT` (`HS256`) for access and refresh tokens instead of `passlib`.
- **Rationale:** `passlib` 1.7.x has well-known incompatibilities with `bcrypt>=4.1` on Python 3.13; using `bcrypt` directly is simpler, faster, and avoids runtime deprecation errors.

## 4. Default LLM Provider & Safety Boundary
- **Decision:** Default `LLM_PROVIDER=rule_based` in `.env.example` and automatically fall back to the deterministic column-aware rule-based planner if an external LLM provider key is missing, fails, times out, or returns invalid JSON (after 1 retry).
- **Rationale:** Guarantees the platform runs deterministically out of the box without API keys (matching the internship report's verified safety boundary) while supporting live Gemini, OpenAI, Anthropic, and local Ollama/LM Studio endpoints via `.env`.

## 5. Forecasting & Validation Method
- **Decision:** Implement **rolling-origin (walk-forward) expanding-window validation** across up to 5 candidates (`LinearRegression+Month`, `Holt-Winters`, `RandomForest`, `XGBoost`, and `ARIMA` when series length permits), falling back to simpler trend/seasonal-naive models on short series (< 18 periods), and computing 95% prediction intervals from out-of-sample walk-forward residuals (`± 1.96 * walk_forward_rmse`) alongside empirical coverage.
- **Rationale:** Addresses Section 1.4 and internship report Section 13's critique of single-split hold-out leakage/instability.

## 6. Frontend Visualization & Workflow UI
- **Decision:** Use **Recharts** for interactive business charts (actual vs. forecast line with shaded interval, brush/zoom, breakdown bar, donut, cumulative area, scatter, correlation matrix) and **React Flow (`@xyflow/react`)** for interactive workflow node/edge editing, paired with TanStack Query + Zustand + Tailwind CSS v4 + shadcn/Radix components.
- **Rationale:** Recharts integrates idiomatically with React 19 + TypeScript strict mode and responsive Tailwind containers.

## 7. Narrative Verification & Server-Side Exports
- **Decision:** Keep numeric KPIs, rolling-origin forecast selection, scenario simulations (`simulate_scenario`), and natural-language Q&A strictly deterministic or verified via `verify_llm_narrative_numbers()` against `RunResult` JSON before display.
- **Rationale:** Prevents fabricated financial figures even when an external LLM provider is enabled. Server-side ReportLab PDF, OpenPyXL multi-sheet XLSX, and standalone HTML reports share the exact same `RunResult` payload and Matplotlib visuals as the web UI.

## 8. Playwright Local Chrome Channel
- **Decision:** Configure Playwright (`frontend/playwright.config.ts`) to use the local installed Chrome channel in non-CI Windows environments (falling back to standard Chromium in CI).
- **Rationale:** Enables immediate headless/headed browser E2E verification without external binary downloads while remaining standard in GitHub Actions Linux runners.
