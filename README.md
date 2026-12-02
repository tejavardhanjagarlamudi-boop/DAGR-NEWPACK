# AI-Powered Intelligent Business Analytics & Predictive Workflow Automation Platform

A production-oriented business analytics, predictive forecasting, and LangGraph workflow automation SaaS platform transformed from the legacy `dagr-packs` prototype. Upload any `CSV`, `XLSX`, or `JSON` dataset, profile column semantics and data quality, generate and visually customize validated LangGraph pipelines, monitor live node execution over Server-Sent Events (SSE), explore interactive Recharts dashboards, ask grounded questions, run deterministic what-if scenarios, and export executive `PDF`, `Excel (.xlsx)`, and `HTML` reports.

---

## System Architecture

```mermaid
flowchart LR
    UI["React 19 + TypeScript UI (Recharts + React Flow)"] -->|JWT + REST /api/*| API["FastAPI + RBAC + Rate Limiter"]
    UI -->|SSE /api/runs/:id/events| API
    API -->|Upload & Profile| Scan["Schema Scanner & Quality Profiler"]
    Scan -->|Metadata Only| Plan["AI Workflow Planner + Rule-Based Fallback"]
    Plan -->|JSON DAG Spec| Val["Strict Validator & APPROVED_REGISTRY"]
    Val -->|Validated Spec| Worker["RunWorkerManager Pool"]
    Worker -->|Execute| LG["LangGraph StateGraph + SqliteSaver Checkpoints"]
    LG --> Nodes["13 Column-Aware Analytics Nodes"]
    API --> DB[(PostgreSQL / SQLite via SQLAlchemy 2 + Alembic)]
    API --> Exports["PDF (ReportLab) / XLSX (OpenPyXL) / HTML"]
    API --> QA["Grounded Q&A + Arithmetic Scenario Engine"]
```

Further documentation:
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — system data flow, AI safety boundaries, and node graph internals
- [`docs/DECISIONS.md`](docs/DECISIONS.md) — engineering trade-offs and defaults
- [`docs/CHANGELOG_FROM_ORIGINAL.md`](docs/CHANGELOG_FROM_ORIGINAL.md) — removed legacy DAGR modules and migrated components

---

## Core Safety & Trust Principles

1. **Metadata-Only LLM Planning:** External LLM providers (`gemini`, `openai`, `anthropic`, `local`) receive **only** column names, inferred types (`numeric`, `datetime`, `categorical`, `identifier`), semantic roles, missing percentages, and user goals — raw dataset rows never leave the server.
2. **Strict Registry & Validator:** Planners output node IDs and edges strictly checked against `APPROVED_REGISTRY` (`backend/app/workflows/registry.py`) for unapproved nodes, cycles, self-loops, missing prerequisites, and max node count (`20`). Arbitrary LLM code execution is impossible.
3. **Zero Fabricated Metrics:** KPIs, model comparisons, predictions, and what-if scenarios are computed in pure Python (`pandas`, `statsmodels`, `scikit-learn`, `xgboost`). LLM Q&A and executive narratives pass numeric grounding checks (`verify_llm_narrative_numbers`) or automatically fall back to deterministic output.
4. **Actuals vs. Forecasts Clearly Separated:** Rolling-origin (walk-forward) out-of-sample validation selects the lowest-MAE model among Linear Regression + Month dummies, Holt-Winters, Random Forest, ARIMA, and XGBoost, displaying empirical 95% interval coverage and explicit statistical disclaimers.

---

## Quick Start (< 10 Steps)

### Option A: Local Development (SQLite + Vite)

1. **Configure environment:**
   ```bash
   cp .env.example .env
   ```
2. **Create/activate Python 3.11–3.13 environment & install backend packages:**
   ```bash
   pip install -e .
   ```
3. **Generate synthetic sample CSV datasets (`Company_Sales.csv`, `Company_Finance.csv`, `Company_Customers.csv`):**
   ```bash
   python scripts/generate_sample_data.py
   ```
4. **Apply database schema migrations:**
   ```bash
   alembic -c backend/alembic.ini upgrade head
   ```
5. **Seed demo users, sample datasets, and initial completed runs (optional, recommended):**
   ```bash
   python scripts/seed.py
   ```
6. **Start the FastAPI backend (`http://127.0.0.1:8090`):**
   ```bash
   uvicorn backend.app.main:app --host 127.0.0.1 --port 8090 --reload
   ```
7. **Install and launch the React frontend (`http://localhost:5173`):**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

### Option B: Docker Compose (PostgreSQL 16 + API + Nginx Web)

```bash
cp .env.example .env
docker compose up --build -d
```
- Web UI: `http://localhost:3000`
- FastAPI OpenAPI Docs: `http://localhost:8090/docs`

---

## Demo Seed Accounts & Sample Datasets

Running `python scripts/seed.py` creates three demo accounts (synthetic datasets preloaded):

| Role | Email | Password | Permissions |
|---|---|---|---|
| `admin` | `admin@aetheris.ai` | `DemoAdmin123!` | Full access, runtime LLM/horizon config, user roles, audit logs |
| `analyst` | `analyst@aetheris.ai` | `DemoAnalyst123!` | Upload datasets, edit column maps, plan & execute runs, export reports |
| `viewer` | `viewer@aetheris.ai` | `DemoViewer123!` | Read-only access to shared synthetic datasets, results dashboards, and exports |

Three generated synthetic business datasets are included in [`data/samples/`](data/samples/):
1. `Company_Sales.csv` — Multi-region multi-product retail sales with seasonality
2. `Company_Finance.csv` — Monthly revenue, operating expenses, profit, and injected outlier anomalies
3. `Company_Customers.csv` — Transaction ledger with `Customer_ID`, `Segment`, `Product`, and repeat cohorts

---

## Key Environment Variables (`.env.example`)

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./storage/analytics.db` | SQLAlchemy 2 DB URL (`postgresql+psycopg://...` in Docker/prod) |
| `LANGGRAPH_CHECKPOINT_DB` | `./storage/checkpoints.db` | SQLite checkpoint store path for LangGraph `SqliteSaver` |
| `JWT_SECRET_KEY` | dev placeholder | HS256 signing key (must override in production) |
| `CORS_ORIGINS` | localhost `:5173,:4173,:3000` | Comma-separated allowed browser origins |
| `MAX_UPLOAD_SIZE_MB` | `25` | Upload file size ceiling enforced by API |
| `LLM_PROVIDER` | `rule_based` | `rule_based`, `gemini`, `openai`, `anthropic`, or `local` |
| `LLM_RATE_LIMIT_PER_MINUTE` | `30` | Sliding-window per-user rate limit for `/plan` and `/ask` |
| `DEFAULT_FORECAST_HORIZON` | `6` | Default forecast horizon in months (`1–24`) |

---

## API Overview

Interactive Swagger documentation is available at `/docs` when running the backend:

- **Auth:** `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/refresh`, `GET /api/me`
- **Datasets:** `POST /api/datasets`, `GET /api/datasets`, `GET /api/datasets/{id}`, `GET /api/datasets/{id}/preview`, `PUT /api/datasets/{id}/column-mapping`, `POST /api/datasets/{id}/plan`, `DELETE /api/datasets/{id}`
- **Workflows & Runs:** `GET /api/workflows/registry`, `POST /api/workflows/validate`, `POST /api/runs`, `GET /api/runs/{id}`, `GET /api/runs/{id}/events` (SSE), `POST /api/runs/{id}/cancel`
- **Analytics, Q&A & Exports:** `GET /api/runs/{id}/results` (supports live `start_date`, `end_date`, `product`, `region` filters), `POST /api/runs/{id}/ask`, `POST /api/runs/{id}/scenario`, `GET /api/runs/{id}/charts/{chart_id}`, `GET /api/runs/{id}/report?format=pdf|xlsx|html`, `POST /api/runs/{id}/share`, `GET /api/share/{token}`
- **Admin:** `GET /api/admin/users`, `PATCH /api/admin/users/{id}`, `GET /api/admin/audit-logs`, `GET/PUT /api/admin/settings`

---

## Running Tests & Quality Checks

```bash
# Backend type checks and test suite
mypy backend/app
pytest -v backend/tests

# Frontend lint, production TypeScript build, and unit/component tests
cd frontend
npm run lint
npm run build
npm test

# End-to-end Playwright test (against running API on :8090 and Vite on :5173)
npx playwright test
```

---

## Known Limitations & Operational Notes

- **Statistical Intervals:** Prediction intervals are computed from expanding rolling-origin validation residuals (`forecast ± 1.96 × RMSE`) and provide statistical decision support rather than guaranteed outcomes.
- **Short Time Series:** Datasets spanning fewer than 6 monthly periods fall back to a baseline mean forecast without seasonal decomposition; fewer than 18 months skip seasonal Holt-Winters / ARIMA lag features.
- **SQLite vs. PostgreSQL:** SQLite is convenient for local single-user development and automated tests, while PostgreSQL 16 (configured in `docker-compose.yml`) is recommended for concurrent multi-user deployments.
- **Docker Verification Note:** Dockerfiles, Nginx reverse-proxy configuration, `docker-compose.yml`, and `.github/workflows/ci.yml` are included and schema-checked in CI; `docker` CLI was not pre-installed on the Windows build machine, so container image builds should be verified on a Docker-enabled host or GitHub Actions runner.
