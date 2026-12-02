# System Architecture

The **AI-Powered Intelligent Business Analytics and Predictive Workflow Automation Platform** converts raw multi-format tabular business files (`CSV`, `XLSX`, `JSON`) into interactive dashboards, rolling-origin predictive forecasts, risk alerts, customer insights, grounded Q&A, and executive PDF/Excel/HTML reports.

## High-Level Component Architecture

```mermaid
flowchart LR
    U[Browser React + TypeScript UI] -->|JWT Auth & REST /api/*| API[FastAPI Backend + RBAC + Rate Limiter]
    U -->|EventSource SSE /api/runs/:id/events| API
    API -->|Upload & Profile| SCAN[Scanner & Quality Profiler]
    SCAN -->|Schema Metadata Only| PLAN[AI Workflow Planner + Rule-Based Fallback]
    PLAN -->|JSON DAG Spec| VAL[Strict Spec Validator & APPROVED_REGISTRY]
    VAL -->|Validated Spec| WORKER[RunWorkerManager ThreadPool]
    WORKER -->|Execute| LG[LangGraph StateGraph + SqliteSaver Checkpointer]
    LG --> NODES[13 Column-Aware Analytics Nodes]
    NODES -->Charts[Matplotlib PNG + Recharts JSON]
    API --> DB[(PostgreSQL / SQLite via SQLAlchemy 2 + Alembic)]
    API --> REP[PDF ReportLab / XLSX OpenPyXL / HTML Generator]
    API --> QA[Grounded Q&A + Deterministic Scenario Simulator]
```

## Security & AI Safety Boundary

1. **Metadata-Only Planning**: External or local LLM providers (`gemini`, `openai`, `anthropic`, `local`) receive ONLY column names, detected kinds (`numeric`, `datetime`, `categorical`, `identifier`), semantic roles, missing percentages, aggregate stats, and user goal text — zero raw dataset rows ever leave the server.
2. **No Dynamic Code Execution**: Planners select only node IDs and edges from `APPROVED_REGISTRY` (`backend/app/workflows/registry.py`).
3. **Strict Pre-Execution Validation**: `backend/app/workflows/validator.py` rejects unapproved node names, malformed edges, self-loops, cycles, missing prerequisite dependencies, or graphs exceeding 20 nodes.
4. **Grounded Q&A and Narrative Verification**: `backend/app/analytics/reporting.py` (`verify_llm_narrative_numbers`) checks that every numeric token mentioned in LLM-written narrative or Q&A appears in the computed `RunResult` JSON; ungrounded responses trigger automatic fallback to deterministic text.
5. **Authentication & Governance**:
   - JWT access/refresh tokens + `bcrypt` password hashing (`backend/app/core/security.py`).
   - RBAC (`admin`, `analyst`, `viewer`) + dataset/run ownership isolation (`backend/app/api/deps.py`).
   - Sliding-window rate limiting on AI endpoints (`/plan`, `/ask`).
   - Persistent SHA-256 hashed `AuditLog` entries (`backend/app/services/audit.py`).

## Analytics Execution Graph (`LangGraph StateGraph`)

All 13 approved nodes operate over `AnalyticsState` (`TypedDict` JSON-serializable state stored alongside SQLite checkpoints) while keeping raw DataFrames cleanly in server memory / `cleaned.csv` on disk:

- **Ingestion**: `validate` → `clean` (with conditional edge checking usable target & date columns before continuing)
- **Descriptive & Diagnostic**: `monthly_revenue`, `profit`, `top_products`, `regional`, `trends`
- **Predictive**: `forecast` (expanding rolling-origin validation comparing `LinearRegression+Month`, `HoltWinters`, `RandomForest`, `ARIMA`, and `XGBoost`; selects lowest MAE; outputs 95% intervals + empirical coverage + short-series fallback)
- **Prescriptive & Risk**: `risk` (z-score anomaly detection + volatility metrics), `report`
- **Customer Analytics**: `customer_segmentation` (RFM + KMeans), `retention` (repeat rate & cohort table)
- **Visualization**: `charts` (Matplotlib PNGs for Reports alongside structured series for interactive Recharts)

## Frontend Architecture (`frontend/`)

- **Routing**: React Router DOM v7 with 9 routes (`/auth`, `/`, `/datasets`, `/datasets/:id`, `/workflows`, `/runs`, `/runs/:id`, `/runs/:id/results`, `/reports`, `/shared/:token`, `/settings`).
- **State & Client**: Zustand (`useAppStore`) for auth session/theme/toasts + TanStack Query + auto-generated `@hey-api/openapi-ts` client (`frontend/src/client/`).
- **Visualizations & Canvas**: Recharts (actual vs forecast with shaded 95% bands & brush zoom, breakdown bar, regional donut, cumulative area, scatter, correlation matrix, scenario bars) + React Flow (`@xyflow/react`) interactive DAG builder.
