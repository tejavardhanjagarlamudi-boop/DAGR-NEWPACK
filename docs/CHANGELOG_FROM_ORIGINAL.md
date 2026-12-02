# Changelog from Original `dagr-packs` Repository

This document records what was kept, refactored, added, and removed when converting `dagr-packs` into the **AI-Powered Business Analytics and Predictive Workflow Automation Platform**.

## Removed (Legacy / Out-of-Scope / Bloat)
- `packs/sample/` (`Block01`–`Block10`, sample DAGs) and `template/` (`BlockTemplate`, `DAGTemplate`) — replaced by the fixed `APPROVED_REGISTRY` of LangGraph analytics nodes.
- `packs/risk/{exposure,factor_risk,returns,risk_distribution,sensitivity,stress_testing,var_es}/` & `tests/packs/risk/` — quantitative finance portfolio-risk blocks (VaR, Kupiec backtest, XIRR, duration/convexity, factor exposure) replaced by general business/sales/finance/customer analytics.
- `packs/risk/data/pdf_reader.py` — arbitrary path regex PDF reader removed.
- `exces/` (`mock_portfolio_v2.md`, `benchmark_portfolio_v2.md`, `draft_retruns_master.md`, `portfolio_returns.md`) — markdown portfolio fixtures replaced by real uploaded CSV/XLSX/JSON files and synthetic sample datasets in `data/samples/`.
- `agent/{parent_agent,conversation_agent,dag_generator,data_binder,action_engine,ontological_stitcher,template_finder,patch_agent,risk_stager,subagents,repair_agent,F1_agent,compliance_guardrails,prompts,models}.py` — legacy DAGR multi-agent runtime patching/fuzzy binding replaced by metadata-only `planner`, strict `validator`, and `LangGraph` engine.
- `runtime/dag/`, `runtime/library.py`, `runtime/embedding_store.py`, `runtime/embedding_models.py`, `runtime/dataframe_schema.py`, `runtime/models.py`, `runtime/server.py`, `runtime/execution_status.py`, `runtime/settings.json` — replaced by `backend/app/` (FastAPI + SQLAlchemy 2 + LangGraph).
- `runtime/dag/execution_cache.json` (59.5 MB), `.chroma/` (2.48 MB), `scripts/.chroma/`, `test_temp.pdf`, `dashboard.png` — runtime caches and temporary artifacts removed.
- `scratch/` and legacy `scripts/{generate_embeddings,trace_console,verify_dagr_engine}.py` — replaced by `scripts/generate_sample_data.py` and `scripts/seed.py`.
- Legacy `sample-website/src/pages/{DAGsList,DAGDetail,BlocksList,BlockDetail,Chat}.tsx` and old `sample-website/src/client/` — replaced by the 9-view analytics dashboard inside `frontend/`.

## Kept / Adapted as Reference
- **Multi-provider LLM switcher** (`agent/llm.py` + `agent/mock_llm.py`) -> adapted into `backend/app/ai/providers.py` (`LLMProvider` abstraction supporting RuleBased, Gemini, OpenAI, Anthropic, and Local OpenAI-compatible endpoints) and `backend/app/ai/planner.py`.
- **Data profiling & validation checks** (`packs/risk/data/data_profiling.py`, `data_validation.py`) -> refactored into column-role-aware `backend/app/services/scanner.py` and `backend/app/analytics/cleaning.py`.
- **ReportLab styling & flowables** (`packs/risk/data/pdf_generator.py`) -> adapted and extended into `backend/app/services/reporting/pdf_report.py` with embedded Matplotlib charts, forecast tables, methodology, and limitations.
- **Audit logging & SHA-256 hashing** (`runtime/audit/audit_log.py`) -> upgraded to persistent SQLAlchemy `AuditLog` in `backend/app/services/audit.py`.
- **Severity-tagged warnings** (`runtime/exceptions/execution_error.py`) -> carried into dataset profile & risk warnings.
- **Frontend toolchain** (`sample-website/` Vite + React + TypeScript + Tailwind CSS v4 + shadcn `ui/{badge,button,card}.tsx` + `@hey-api/openapi-ts`) -> moved to `frontend/` and fixed/extended into full SaaS analytics UI.

## Added (New Capabilities)
- PostgreSQL/SQLite persistence with SQLAlchemy 2 & Alembic migrations (`users`, `datasets`, `dataset_profiles`, `workflow_specs`, `workflow_runs`, `node_events`, `run_results`, `audit_logs`).
- JWT authentication, bcrypt password hashing, RBAC (`admin`, `analyst`, `viewer`), resource ownership enforcement, rate limiting, and env-driven CORS.
- File upload validation (CSV/XLSX/JSON, MIME/parse/size checks) and column-role detection + editable column mapping.
- Metadata-only AI workflow planner with JSON-schema validation, 1 retry, and automatic rule-based fallback.
- Strict workflow validator (`APPROVED_REGISTRY`, edge validation, cycle check, max-nodes limit, dependency checks).
- Real LangGraph `StateGraph` engine with shared `TypedDict` state, conditional routing, SQLite checkpointing, cancellation, and live SSE node event streaming.
- 13 column-aware analytics nodes including rolling-origin forecasting (LinReg+Month, Holt-Winters, RandomForest, XGBoost, ARIMA), anomaly detection, RFM/KMeans customer segmentation, cohort retention, charts, recommendations, and explicit scenario simulation.
- Server-side PDF, Excel (`openpyxl`), and HTML report exports + grounded natural-language Q&A (`POST /api/runs/{id}/ask`).
- Interactive React SaaS dashboard (9 routes) with React Flow, Recharts, dark/light theme, Vitest + RTL tests, Playwright E2E, Docker Compose, and GitHub Actions CI.
