# Project Scan & Gap Analysis (`dagr-packs` -> AI-Powered Business Analytics & Predictive Workflow Automation Platform)

> **Scan Date:** 2026-12-02  
> **Scanned Workspace:** `c:\Users\Teja\D.A.G.R` (primary codebase: `c:\Users\Teja\D.A.G.R\dagr-packs`)  
> **Reference Specs:** `PROJECT_BUILD_PROMPT.md`, attached B.Tech Internship Report (*"AI-Powered Intelligent Business Analytics and Predictive Workflow Automation Platform"*), and `dagr-packs/README.md`.

---

## 1. Inventory

### 1.1 Workspace & Folder Tree

At the parent folder `c:\Users\Teja\D.A.G.R\`:
- `.venv/` — Python 3.13.14 virtual environment (pre-populated with Poetry packages, including `langgraph`).
- `D.A.G.R/` — Empty git repository (`1d753c0 Initial commit`, containing only `.git/` and `.gitattributes`).
- `dagr-packs/` — The active DAGR Packs monorepo (179 git-tracked files; `origin` = `jaisaipavan/dagr-packs.git`, `upstream` = `aegion-dynamic/dagr-packs.git`).

```text
dagr-packs/
├── .chroma/                        # Local ChromaDB SQLite + HNSW index (~2.48 MB, gitignored)
├── .env                            # Local environment config (gitignored; contains active GEMINI_API_KEY)
├── .gitignore
├── .vscode/settings.json           # Pytest runner settings
├── README.md                       # MVP DAGR Packs server & block library documentation
├── pyproject.toml                  # Poetry config (Python >=3.12,<4.0, entry points)
├── poetry.lock                     # Locked Python dependencies (513 KB)
├── test_temp.pdf                   # Leftover test PDF artifact (1.4 KB, gitignored)
├── agent/                          # Multi-agent DAG planning, guardrails, binding & self-repair
│   ├── F1_agent.py                 # Sandboxed critic-corrector DAG validation/repair loop
│   ├── action_engine.py            # Mutates exces/mock_portfolio_v2.md, session.json, settings.json
│   ├── compliance_guardrails.py    # Scans edges and injects DataValidationBlock anonymizer nodes
│   ├── conversation_agent.py       # Intent parser -> StructuredTask (LLM + keyword fallback)
│   ├── dag_generator.py            # Prompt -> Math desc -> Atomic actions -> ChromaDB block mapping
│   ├── data_binder.py              # Parses markdown portfolio tables & synthesizes random-walk prices
│   ├── llm.py                      # Provider switcher: MockLLM / Local Ollama / Gemini / Azure OpenAI
│   ├── mock_llm.py                 # Deterministic offline LangChain BaseChatModel mock
│   ├── models.py                   # Pydantic schemas for agent outputs
│   ├── ontological_stitcher.py     # LLM-generated text config on TransitionDAGNode
│   ├── parent_agent.py             # Orchestrator: centralized / hybrid / delegated routing & writebacks
│   ├── patch_agent.py              # Surgical patcher for predefined DAG templates
│   ├── prompts.py                  # LangChain ChatPromptTemplates for all sub-agents
│   ├── repair_agent.py             # Runtime crash diagnosis & PatchInstruction generator
│   ├── risk_stager.py              # Classifies nodes (SAFE/WARNING/CRITICAL) & injects approval flags
│   ├── subagents.py                # DataAgent, RiskAgent, ReportAgent domain subgraph generators
│   └── template_finder.py          # Matches request to predefined DAGTemplate (LLM + keyword fallback)
├── exces/                          # Static markdown portfolio & formula documentation
│   ├── benchmark_portfolio_v2.md   # S&P 50 custom benchmark holdings (50 assets)
│   ├── draft_retruns_master.md     # ISO 5807 risk analytics process diagrams
│   ├── mock_portfolio_v2.md        # Mutable markdown portfolio table (52 assets)
│   └── portfolio_returns.md        # Financial returns formulas & flowcharts
├── packs/                          # Auto-discovered BlockTemplate & DAGTemplate packages (37 blocks, 12 DAGs)
│   ├── sample/                     # Demo blocks Block01–Block10 + 3 sample DAGs
│   ├── system/                     # TransitionBlock + system_transition DAG
│   └── risk/                       # 26 financial risk blocks + 8 predefined risk DAGs
│       ├── data/                   # DataIngestionBlock, DataProfilingBlock, DataValidationBlock, PDFReaderBlock, PDFGeneratorBlock
│       ├── exposure/               # ExposureAnalysisBlock, ConcentrationAnalysisBlock
│       ├── factor_risk/            # FactorExposureBlock, FactorContributionBlock, TrackingErrorBlock
│       ├── returns/                # ReturnsCalculationBlock, CAGRBlock, AlphaCalculationBlock, ExpectedReturnBlock, FXConversionBlock, IRRXIRRBlock, PriceAdjustmentBlock
│       ├── risk_distribution/      # DistributionStatsBlock, DrawdownBlock, VolatilityBlock
│       ├── sensitivity/            # BetaCalculationBlock, DurationConvexityBlock
│       ├── stress_testing/         # StressTestBlock
│       └── var_es/                 # VaRHistoricalSimulationBlock, ExpectedShortfallBlock, VaRBacktestingBlock
├── runtime/                        # Core FastAPI server & custom NetworkX execution engine
│   ├── audit/audit_log.py          # In-memory AuditLog with SHA-256 parameter/input hashing
│   ├── dag/
│   │   ├── dag.py                  # DAG, DAGNode, TransitionDAGNode, Edge, state transitions
│   │   ├── exceptions.py           # DAGValidationError, BlockNotFoundError, InvalidStateTransitionError
│   │   ├── execution_cache.json    # 59.5 MB JSON output cache on disk (gitignored)
│   │   ├── execution_engine.py     # Async level-by-level topological executor + file cache + live repair
│   │   └── execution_run.py        # Execution run stub (254 B)
│   ├── exceptions/                 # ExecutionError (P0/P1/P2 severity) & ExceptionQueue
│   ├── dataframe_schema.py         # ColumnSchema, DataFrameSchema & validation helpers
│   ├── embedding_models.py         # Pydantic models for ChromaDB block/DAG metadata
│   ├── embedding_store.py          # ChromaDB client & semantic search (local or Azure OpenAI embeddings)
│   ├── execution_status.py         # Enum: VALIDATING, PENDING, RUNNING, COMPLETED, FAILED, SKIPPED
│   ├── library.py                  # Singleton block/DAG auto-discovery + fuzzy block ID resolver
│   ├── models.py                   # FastAPI request/response Pydantic models
│   ├── server.py                   # FastAPI app (REST endpoints + /ws/chat WebSocket)
│   └── settings.json               # Mutable JSON persisted by ActionEngine (currently base_currency=EUR)
├── sample-website/                 # React + TypeScript + Vite frontend (12 .tsx, 17 .ts files)
│   ├── openapi-ts.config.ts        # @hey-api/openapi-ts pointing at http://localhost:8090/openapi.json
│   ├── package.json
│   ├── tsconfig.app.json / vite.config.ts
│   └── src/
│       ├── App.tsx                 # Routes: /, /dags, /dags/:dagId, /blocks, /blocks/:packName/:blockId, /chat
│       ├── client/                 # Auto-generated OpenAPI SDK & types
│       ├── components/             # Layout.tsx + ui/{badge,button,card}.tsx
│       ├── context/ChatContext.tsx # WebSocket client context
│       └── pages/                  # DAGsList, DAGDetail, BlocksList, BlockDetail, Chat
├── scratch/                        # Ad-hoc manual test scripts (5 untracked + 1 tracked)
├── scripts/                        # CLI scripts: generate_embeddings.py, trace_console.py, verify_dagr_engine.py
├── template/                       # Abstract base classes: BlockTemplate, DAGTemplate
└── tests/                          # Pytest suite (root integration tests + tests/packs/risk/* unit tests)
```

### 1.2 Languages, Frameworks, & Observed Package Versions

- **Backend Python (`c:\Users\Teja\D.A.G.R\.venv\Scripts\python.exe`):** Python `3.13.14`
  - **Installed & declared in `pyproject.toml`:** `fastapi 0.128.0`, `pydantic 2.12.5`, `uvicorn 0.40.0`, `networkx 3.6.1`, `pandas 2.3.3`, `numpy 2.4.1`, `scipy 1.17.0`, `scikit-learn 1.8.0`, `matplotlib 3.10.8`, `seaborn 0.13.2`, `langchain 1.2.6`, `langchain-openai 1.1.7`, `chromadb 1.4.1`, `python-dotenv 1.2.1`, `pypdf 6.12.2`, `reportlab 4.5.1`.
  - **Installed in `.venv` (transitive / manual, not in `pyproject.toml`):** `langgraph 1.0.6`, `langgraph-checkpoint 4.0.0`, `langgraph-prebuilt 1.0.6`, `langchain-core 1.2.7`, `openai 2.16.0`, `bcrypt 5.0.0`, `pydantic-settings 2.14.1`.
  - **Dev tools installed:** `pytest 9.0.2`, `httpx 0.28.1`, `mypy 1.19.1`, `pylint 4.0.4`, `pyright 1.1.408`, `black 26.1.0`, `isort 7.0.0`.
  - **Missing for target platform:** `sqlalchemy` (2.x), `alembic`, `psycopg[binary]`/`psycopg2-binary`, `statsmodels` (for Holt-Winters / ARIMA), `xgboost` (optional forecaster), `openpyxl` (XLSX read + export), `python-multipart` (FastAPI file uploads), `pyjwt` / `passlib` (JWT auth), `slowapi` (or custom rate limiter), `langgraph-checkpoint-sqlite` / `langgraph-checkpoint-postgres`.
- **Frontend (`sample-website/`):** Node `v24.16.0`, npm `11.13.0`
  - **Installed:** `react 19.2.0`, `react-dom 19.2.0`, `react-router-dom 7.12.0`, `tailwindcss 4.1.18`, `@tailwindcss/vite 4.1.18`, `@radix-ui/react-slot 1.2.4`, `lucide-react 0.562.0`, `@hey-api/openapi-ts 0.90.7`, `typescript ~5.9.3`, `vite 7.2.4`, `eslint 9.39.1`.
  - **Missing for target platform:** `@tanstack/react-query`, `zustand`, `recharts` (or `echarts` / `echarts-for-react`), `@xyflow/react` (React Flow), Radix UI primitives (`tabs`, `dialog`, `select`, `dropdown-menu`, `switch`, `toast`/sonner), `vitest`, `@testing-library/react`, `playwright`.

### 1.3 Entry Points & How to Run

| Component | Entry Point | Command | Default Bind / Port |
| --- | --- | --- | --- |
| FastAPI Backend | `runtime.server:main` (`dagr-serve`) | `poetry run dagr-serve` or `uvicorn runtime.server:app --port 8090` | `127.0.0.1:8090` (overridden by `PORT`) |
| Frontend Dev Server | `sample-website/src/main.tsx` | `cd sample-website && npm run dev` | Vite `:5173` (proxies `/api` & `/ws` -> `:8090`) |
| Embedding Indexer | `scripts.generate_embeddings:main` | `poetry run generate-embeddings` | Writes to `.chroma/` |
| Automated Tests | `tests/` | `pytest -q` | In-process `TestClient` & unit tests |
| Trace / Verification CLI | `scripts/trace_console.py`, `scripts/verify_dagr_engine.py` | `python scripts/verify_dagr_engine.py` | Interactive / script |

### 1.4 Environment Variables

- **Backend (`dagr-packs/.env`, gitignored; no `.env.example` exists):**
  - `USE_MOCK_LLM`, `USE_LOCAL_LLM`, `LOCAL_LLM_BASE_URL`, `LOCAL_LLM_MODEL`, `LOCAL_LLM_API_KEY`
  - `USE_GEMINI_LLM`, `GEMINI_API_KEY` (**currently populated with a live key on disk**), `GEMINI_MODEL`, `GEMINI_BASE_URL`
  - `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT_NAME`, `AZURE_OPENAI_API_VERSION`, `AZURE_OPENAI_EMBEDDING_DEPLOYMENT` (referenced in `runtime/embedding_store.py`)
  - `PORT` (referenced in `runtime/server.py`)
- **Frontend (`sample-website/.env`, tracked/local):**
  - `VITE_API_URL=http://localhost:8099` (mismatched with server default `8090`)
  - `VITE_WS_URL=ws://localhost:8099/ws/chat` (mismatched with server default `8090`)

---

## 2. Architecture As-Is

### 2.1 Observed Data & Control Flow

```text
[React SPA: sample-website]
  ├─ REST (@hey-api/openapi-ts) ──► runtime/server.py (/health, /packs, /dags, /search, /execute)
  └─ WebSocket (/ws/chat) ───────► ParentAgent (in-memory per-WS session)
                                      │
        ┌─────────────────────────────┼─────────────────────────────┐
        ▼                             ▼                             ▼
  Writeback keywords            Image scan keywords          DAG keywords / chat
  (ActionEngine)                (reads local path!)          (ConversationAgent)
        │                                                           │
        ▼                                            ┌──────────────┼──────────────┐
  Mutates disk files:                                ▼              ▼              ▼
  - exces/mock_portfolio_v2.md                 Centralized       Hybrid        Delegated
  - runtime/settings.json                     (TemplateFinder   (DataAgent,    (single
  - runtime/session.json                       + PatchAgent /    RiskAgent,     domain
                                               DAGGenerator)     ReportAgent)   subagent)
                                                     └──────────────┬──────────────┘
                                                                    ▼
                                                     OntologicalStitcher (adds transition nodes)
                                                     ComplianceGuardrails (adds anonymizer nodes)
                                                     RiskStager (adds requires_approval flags)
                                                     F1 Critic-Corrector (repairs invalid DAG)
                                                                    │
                                                                    ▼
                                                     DataBinder.bind_portfolio_data()
                                                     (reads markdown portfolio + generates
                                                      synthetic random-walk prices + LLM bind)
                                                                    │
                                                                    ▼
                                                     ExecutionEngine (NetworkX topological_generations)
                                                     - Caches JSON outputs in 59.5 MB execution_cache.json
                                                     - Runs node.execute() in thread pool (NO data flow
                                                       from upstream outputs to downstream inputs!)
                                                     - On crash: RuntimeRepairAgent + PatchAgent
```

### 2.2 Layer Breakdown

- **Frontend:** 5-page React 19 + Tailwind v4 app (`DAGsList`, `DAGDetail`, `BlocksList`, `BlockDetail`, `Chat`). Uses raw JSON textareas for block inputs and `<pre>` JSON dumps for outputs. No auth, upload, charting, workflow graph viewer, filters, or reporting UI.
- **Backend:** Single-file FastAPI `runtime/server.py` (513 lines). Synchronous request handlers for `/execute` and `/dags/{dag_id}/execute` block until DAG completes; `/ws/chat` runs `ParentAgent` inside a per-socket connection without persistence or auth.
- **Data Layer:** No SQL database or ORM. Uses static/mutable markdown tables in `exces/`, JSON files (`runtime/settings.json`, `runtime/session.json`, `runtime/dag/execution_cache.json`), and local ChromaDB (`.chroma/`).
- **AI Layer:** `agent/llm.py` creates a LangChain chat model (`MockLLM`, Ollama `ChatOpenAI`, Gemini OpenAI-compat `ChatOpenAI`, or `AzureChatOpenAI`). Multi-agent orchestration lives in `ParentAgent` and sub-modules (`ConversationAgent`, `TemplateFinder`, `PatchAgent`, `DAGGenerator`, `OntologicalStitcher`, `ComplianceGuardrails`, `RiskStager`, `F1`, `RuntimeRepairAgent`, `DataBinder`).
- **Workflow Engine:** Custom `DAG` + `ExecutionEngine` using `networkx.DiGraph` (`topological_generations`), **not LangGraph** (even though `langgraph 1.0.6` is installed in `.venv`). Has node/DAG enum state machine (`VALIDATING -> PENDING -> RUNNING -> COMPLETED/FAILED`) and a `"requires_approval"` pause check, but lacks conditional routing edges, shared state passing between nodes, checkpointing, and live per-node streaming events.

---

## 3. Working vs Broken (Observed Execution & Static Checks)

### 3.1 Commands Executed & Results

| Check | Command | Observed Result |
| --- | --- | --- |
| Pytest suite | `.venv\Scripts\python.exe -m pytest -q` | **176 passed in 38.50s** (block unit tests + sample FastAPI tests + mock agent tests). *Note:* `tests/test_client_example.py` has 0 collected tests (`example_*` functions). |
| Sandbox Python run | `.venv\Scripts\python.exe` (inside sandbox) | **Failed (`The file cannot be accessed by the system`)** because `.venv` links to Microsoft Store AppX Python 3.13 in `WindowsApps`. |
| FastAPI predefined risk DAG | `TestClient(app).post("/dags/risk_portfolio_returns/execute")` | **HTTP 200 with `status: "FAILED"`** — 7 downstream nodes crashed with Pydantic missing-field validation errors. |
| Verification script | `python scripts/verify_dagr_engine.py` | **Partial crash + output bloat** — Step 1 mutated `exces/mock_portfolio_v2.md`; Step 3 failed on `DataValidationBlock` (`raw_data` required) and `PriceAdjustmentBlock` (`raw_prices` required) and emitted >1.25M lines of synthetic price JSON before cancellation. |
| Backend type check | `.venv\Scripts\python.exe -m mypy .` | **Failed: 41 errors in 11 files** (out of 130 checked). |
| Backend linter | `.venv\Scripts\python.exe -m pylint runtime tests` | **Rated 5.97/10** (`E1133` non-iterable in `dataframe_schema.py:37`, cyclic import `R0401`, broad exceptions, duplicate code). |
| Frontend linter | `cd sample-website && npm run lint` | **Failed: 36 problems (33 errors, 3 warnings)** (`react-hooks/refs`, `react-hooks/immutability`, `no-explicit-any`, `only-export-components`, unused vars). |
| Frontend build | `cd sample-website && npm run build` | **Failed: `tsconfig.app.json(29,27): error TS5103: Invalid value for '--ignoreDeprecations'`** (`"6.0"` unsupported in TypeScript 5.9.3). |

### 3.2 Concrete Bugs, Dead Code, Hard-Coded Assumptions, & Secrets

1. **Broken inter-node data flow:** `ExecutionEngine` (`runtime/dag/execution_engine.py`) runs `node.execute()` using only static `node.inputs`; upstream `outputs_model` are **never routed** to downstream nodes (`risk_portfolio_returns` fails immediately on `data_validation`, `price_adjustment`, `fx_conversion`, `returns_calculation`, `irr_xirr`, `alpha_calculation`, `expected_return`).
2. **Broken DataBinder schema alignment:** `DataBinder.bind_portfolio_data()` binds `adjusted_prices` and `prices` instead of `raw_data` (`DataValidationInputs`) and `raw_prices` (`PriceAdjustmentInputs`), causing runtime crashes in `verify_dagr_engine.py`.
3. **Missing attribute crash in `ParentAgent`:** `agent/parent_agent.py:491` references `self.workspace_root`, which is not initialized in `ParentAgent.__init__` (caught by `mypy` and causes `AttributeError` when scanning relative image paths over WebSocket).
4. **Hard-coded paths & columns:**
   - `agent/data_binder.py` & `agent/action_engine.py` hard-code `exces/mock_portfolio_v2.md` and `exces/benchmark_portfolio_v2.md`.
   - `packs/risk/data/data_ingestion.py` routes files by filename substring (`'price'`, `'fx'`, `'position'`, `'transaction'`, `'benchmark'`).
   - `packs/risk/data/data_validation.py` hard-codes `date`, `symbol`, `adj_close`, `rate`, `as_of_date`, and fails any positions dataset whose `as_of_date` is older than `now - 2 days` (`412-MISSING_POSITIONS`).
   - `packs/risk/data/data_profiling.py` only profiles `prices`, `fx_rates`, and `positions` keys with hard-coded `adj_close`.
5. **Port & config drift:** `runtime/server.py` uses port `8090`, `sample-website/.env` points to `8099`, `sample-website/src/client/client.gen.ts` and `ChatContext.tsx` fall back to `8000`, and `vite.config.ts` proxies `/api` -> `8090`.
6. **Bloat / leftover files:** `runtime/dag/execution_cache.json` (`59.5 MB` committed-style local cache), `test_temp.pdf`, `scratch/` scripts, `exces/` markdown fixtures, `packs/sample/block01..10.py`, and uncommitted WIP edits across 19 files in `dagr-packs`.
7. **Unfinished TODOs / placeholders:** `DataIngestionBlock` API fetch (`# Placeholder for API calls`), `TransitionBlock` transformation (`future: a small DSL`), `Chat.tsx` offline placeholder message, `client.gen.ts` TODO comment, `runtime/dag/execution_run.py` stub.
8. **Live secret on disk:** `dagr-packs/.env` contains a real `GEMINI_API_KEY` (not tracked by git, `git ls-files .env` is empty, but should be rotated and replaced with a `.env.example` template).

---

## 4. Gap Analysis Table (Target Specification vs Current Codebase)

| Requirement (Sections 1 & 4) | Exists? | Current File(s) | Action |
| --- | --- | --- | --- |
| Upload CSV / XLSX / JSON with type, size, parse checks | **partial** | `packs/risk/data/data_ingestion.py` (CSV/XLSX path reading only; no upload endpoint, no JSON, no size/content validation) | **build new** (`POST /api/datasets` + `openpyxl` + validation) & **extend** ingestion |
| Dataset scanner (column kinds/roles, missing, duplicates, stats, date range, quality score) | **partial** | `packs/risk/data/data_profiling.py`, `data_validation.py`, `runtime/dataframe_schema.py` (hard-coded to `prices`/`fx_rates`/`positions`) | **extend / refactor** into generic column-role-aware `scanner` service |
| Editable column-role mapping | **no** | — | **build new** (`PUT /api/datasets/{id}/column-mapping` + UI mapping editor) |
| Metadata-only AI workflow planner (`LLMProvider` + JSON schema + retry + rule-based fallback) | **partial** | `agent/llm.py`, `agent/conversation_agent.py`, `agent/dag_generator.py`, `agent/mock_llm.py` (passes free-form chat & portfolio keys, produces DAGR blocks not analytics registry) | **refactor & build new** (`LLMProvider` + strict metadata-only prompt + schema validation + 1 retry + rule-based fallback) |
| Spec validator (approved registry, edges, cycles, max-nodes, dependency rules) | **partial** | `runtime/dag/execution_engine.py:validate_dag`, `agent/F1_agent.py` (checks `Library` + cycles + edges, lacks max-nodes & semantic dependency checks like `forecast` requires `monthly_revenue`) | **extend** into `validator` for approved analytics registry |
| LangGraph execution engine (shared typed state, conditional edges, checkpointing, node events) | **no** (pkg installed) | `runtime/dag/execution_engine.py` uses custom NetworkX `DiGraph`, not LangGraph | **build new** using `langgraph` `StateGraph` + SQLite/Postgres checkpointer + event streaming |
| Column-aware analytics registry (`validate`, `clean`, `monthly_revenue`, `profit`, `top_products`, `regional`, `trends`, `forecast`, `risk`, `customer_segmentation`, `retention`, `charts`, `report`) | **no** (different domain) | `packs/risk/*` has 26 financial portfolio risk blocks; `packs/sample/*` has 10 dummy blocks | **build new** pure unit-testable business analytics nodes; remove/replace unused finance/sample packs |
| Works on 3+ dataset shapes (sales, finance, customers) with dynamic workflows | **no** | `exces/mock_portfolio_v2.md`, `DataBinder` | **build new** column-role-driven planner + 3 synthetic sample datasets & seed script |
| Rolling-origin forecasting (LinReg+month, Holt-Winters, RandomForest, optional XGBoost/ARIMA), MAE/RMSE/MAPE, prediction intervals, empirical coverage, short-series fallback | **no** | — | **build new** (`statsmodels`, `scikit-learn`, optional `xgboost` in `analytics/forecasting.py`) |
| Descriptive, diagnostic, risk, & prescriptive insights (numbers-only LLM phrasing + disclaimer) | **partial** | `agent/parent_agent.py:_generate_conversational_summary` (summarizes DAG runs, no disclaimer/number verification) | **build new** analytics computations + deterministic rules + verified numeric citation wrapper |
| PostgreSQL + SQLAlchemy 2 + Alembic persistence (users, datasets, profiles, specs, runs, events, results, charts, reports, audit logs) | **no** | `runtime/audit/audit_log.py` (in-memory), `runtime/settings.json`, `execution_cache.json` | **build new** SQLAlchemy 2 models + Alembic + PostgreSQL/SQLite env switch |
| Auth (JWT, hashed passwords, refresh), RBAC (`admin`/`analyst`/`viewer`), ownership checks, rate limiting, env CORS | **no** | `runtime/server.py` (open `allow_origins=["*"]`, no auth) | **build new** auth & RBAC middleware, rate limiter, ownership scoping |
| Background execution + SSE / WebSocket live run monitor + cancel | **partial** | `runtime/server.py` (`/ws/chat` only; `/execute` is blocking) | **build new** background worker + `GET /api/runs/{id}/events` SSE stream |
| Natural-language Q&A answered strictly from stored results | **no** | `ParentAgent` handles chat, not grounded Q&A on stored run results | **build new** (`POST /api/runs/{id}/ask` grounded exclusively in stored run JSON) |
| Server-side PDF + Excel + HTML reports matching dashboard | **partial** | `packs/risk/data/pdf_generator.py` (ReportLab styling works, lacks charts, forecast tables, methodology/limitations, XLSX, HTML) | **extend** ReportLab PDF generator + **build new** `openpyxl` XLSX & HTML export |
| Modern SaaS React 18+ TS frontend (9 views: Auth, Home, Datasets, Profile/Mapping, React Flow Builder, Live Monitor, Results Dashboard w/ interactive charts & filters, Reports, Settings/Admin) | **partial** | `sample-website/` (React 19 + TS + Tailwind v4 + OpenAPI client; 5 basic DAGR pages; build & lint currently fail) | **extend / rebuild** into clean `frontend/` with React Flow, Recharts/ECharts, TanStack Query, Zustand, dark/light theme, strict TS |
| Tests (backend unit/integration/security + Vitest/RTL + Playwright E2E) & CI/Docker | **partial** | `tests/` (176 passing DAGR tests; 0 frontend tests; no Dockerfiles, no `docker-compose.yml`, no GitHub Actions) | **extend / build new** backend pytest suite, Vitest + Playwright, Dockerfiles, `docker-compose.yml`, CI |

---

## 5. Risk List

### 5.1 Security Risks
1. **Arbitrary local file disclosure (`CRITICAL`):** `agent/parent_agent.py:485-538` regex-extracts any local filesystem path from chat messages (`scan image <path>`) and reads it via `open(img_path, "rb")`, base64-encoding and sending it to an external LLM. `PDFReaderBlock` likewise opens arbitrary `file_path` strings without directory sandboxing.
2. **Unauthenticated state mutation & no RBAC (`HIGH`):** `runtime/server.py` has no authentication, JWT, or ownership scoping, and `CORSMiddleware` allows `allow_origins=["*"]`. Any WebSocket client can mutate disk state (`ActionEngine` writes `mock_portfolio_v2.md`, `settings.json`, `session.json`).
3. **Exposed API secret on disk (`HIGH`):** `dagr-packs/.env` holds a live `GEMINI_API_KEY`. Even though `.gitignore` excludes `.env`, the key should be rotated and replaced with `.env.example` (plus secret scanning in CI).
4. **Missing upload validation (`HIGH`):** No upload endpoint exists yet; Phase 1–2 must enforce MIME/extension allowlist (`.csv`, `.xlsx`, `.json`), strict max byte limit, filename sanitization, and safe parsing inside an isolated upload store.
5. **LLM-to-execution trust boundary (`MEDIUM`):** Currently `DAGGenerator` + `Library.resolve_block_id` uses fuzzy string matching (`SequenceMatcher > 0.75`) and `RuntimeRepairAgent` mutates DAGs mid-flight. The target platform must **disable fuzzy execution resolution and runtime LLM graph patching**, enforcing exact membership in `APPROVED_REGISTRY` before LangGraph compilation.
6. **Raw SQL / injection risk:** Currently no SQL DB exists; Phase 1 must use SQLAlchemy 2 ORM/parameterized queries exclusively (zero raw SQL string interpolation).

### 5.2 Scalability & Reliability Limits
1. **Blocking 59.5 MB JSON cache I/O (`HIGH`):** `ExecutionEngine.execute()` reads and writes `runtime/dag/execution_cache.json` (`59.5 MB`) synchronously on every node execution, causing multi-second stalls and memory spikes.
2. **Single-process in-memory singletons (`HIGH`):** `Library`, `AuditLog`, and `ParentAgent.conversation_history` live only in RAM and are lost on restart.
3. **Blocking execution endpoints (`MEDIUM`):** `/execute` and `/dags/{dag_id}/execute` hold HTTP connections open for the entire pipeline duration and serialize massive raw row lists inside responses.
4. **Large dataset browser rendering (`MEDIUM`):** Passing full datasets in JSON responses will freeze the UI; previews must be paginated/virtualized and analytics aggregated server-side.

### 5.3 Data-Correctness Bugs
1. **Silent broken wiring (`CRITICAL`):** Predefined risk DAGs (`risk_portfolio_returns`, etc.) fail at runtime because `ExecutionEngine` never passes upstream outputs to downstream inputs.
2. **Synthetic price injection masking real data (`HIGH`):** `DataBinder.generate_historical_prices()` invents geometric Brownian motion data (`np.random.seed(42)`) instead of reading actual uploaded time series.
3. **Stale-date rejection (`MEDIUM`):** `DataValidationBlock` flags valid historical data older than 2 days as `P0` errors (`cutoff_date = now - 2 days`).
4. **Forecasting leakage & overfitting risks to avoid in build:** Prototype report Section 8/13 notes a single 6-month hold-out with 12 regressors on 30 months risks overfitting and unstable model selection. Phase 1 must implement **strict rolling-origin (walk-forward) CV** where scalers/encoders/models fit only on each expanding training fold, plus graceful fallback (`SeasonalNaive` / `LinearTrend`) for short series (< 18 months).

---

## 6. Unnecessary Files Removal / Cleanup Plan

Per your request to remove unnecessary files not required for the target platform while preserving reusable reference pieces:

| Path | Keep / Refactor / Remove | Rationale |
| --- | --- | --- |
| `packs/sample/`, `tests/test_dag_execution.py` | **Remove** (after migrating API/cycle/missing-node validation test patterns to `backend/tests/`) | Dummy `Block01–Block10` stubs are unused in the target analytics platform. |
| `packs/risk/{exposure,factor_risk,returns,risk_distribution,sensitivity,stress_testing,var_es}/` & `tests/packs/risk/...` | **Remove** | Quantitative finance portfolio-risk pack (VaR, Kupiec, duration/convexity, XIRR, factor exposures) is out of scope for the target general business analytics platform. |
| `packs/risk/data/{data_ingestion,data_profiling,data_validation,pdf_generator}.py` | **Refactor into `backend/app/analytics/` & `services/` -> then remove old `packs/`** | Reuse completeness/outlier/duplicate/PDF ReportLab patterns without hard-coded finance schemas. (`pdf_reader.py` regex parser can be removed.) |
| `exces/` (`mock_portfolio_v2.md`, `benchmark_portfolio_v2.md`, `draft_retruns_master.md`, `portfolio_returns.md`) | **Remove** | Replaced by real uploaded CSV/XLSX/JSON files and synthetic sample datasets (`Company_Sales.csv`, `Company_Finance.csv`, `Company_Customers.csv`). |
| `agent/{action_engine,data_binder,ontological_stitcher,template_finder,patch_agent,risk_stager,subagents,repair_agent,F1_agent,compliance_guardrails,dag_generator}.py` | **Remove** (after reusing `llm.py` multi-provider pattern & `mock_llm.py` test hook pattern) | Replaced by metadata-only `planner`, strict `validator`, and `LangGraph` engine (no fuzzy resolution or runtime LLM patching). |
| `runtime/dag/execution_cache.json` (59.5 MB), `.chroma/` (2.48 MB), `scripts/.chroma/`, `test_temp.pdf` | **Remove** | Large runtime caches/vector stores/temp artifacts not required by the fixed-registry LangGraph architecture. |
| `scratch/`, `scripts/{generate_embeddings,trace_console,verify_dagr_engine}.py` | **Remove** (replace `scripts/` with `seed.py` & `generate_sample_data.py`) | Legacy ad-hoc debug scripts tied to old DAGR agents. |
| `sample-website/src/pages/{DAGsList,DAGDetail,BlocksList,BlockDetail,Chat}.tsx` & old `src/client/` | **Replace inside `frontend/`** | Reuse Tailwind v4, Vite, `openapi-ts` setup, and shadcn base components; replace pages with the 9 target SaaS analytics views. |
| `c:\Users\Teja\D.A.G.R\D.A.G.R\` (empty sibling folder) | **Leave untouched or confirm before deleting** | Outside `dagr-packs/`, contains only an empty initial `.git` commit. |

---

## 7. Proposed Implementation Plan

### Phase 0: Cleanup & Target Repo Layout (Est. ~0.5 day)
- Remove legacy finance/sample packs, `exces/`, `scratch/`, `.chroma/`, `execution_cache.json`, `test_temp.pdf`, and legacy multi-agent modules (recording everything in `docs/CHANGELOG_FROM_ORIGINAL.md`).
- Establish target layout inside `dagr-packs/`:
  - `backend/app/{api,core,db,models,schemas,services,workflows,analytics,ai}/` + `backend/tests/`
  - `frontend/` (evolved from `sample-website/`)
  - `data/samples/` (seeded `Company_Sales.csv`, `Company_Finance.csv`, `Company_Customers.csv` via `scripts/generate_sample_data.py`)
  - `docs/{PROJECT_SCAN.md,ARCHITECTURE.md,DECISIONS.md,CHANGELOG_FROM_ORIGINAL.md}`
  - `.env.example`, `Makefile`, `docker-compose.yml`, `README.md`

### Phase 1: Foundation & Backend Core (Est. ~1.5–2 days)
- **Files to add/update:** `pyproject.toml` (add `sqlalchemy`, `alembic`, `psycopg[binary]`, `statsmodels`, `openpyxl`, `python-multipart`, `pyjwt`, `passlib[bcrypt]`, `langgraph`, `langgraph-checkpoint-sqlite`, `xgboost` optional), `backend/app/core/config.py`, `backend/app/core/security.py`, `backend/app/db/session.py`, `backend/app/models/*` (User, Dataset, DatasetProfile, WorkflowSpec, WorkflowRun, NodeEvent, RunResult, AuditLog), Alembic initial migration.
- **Services & Engine:**
  - `backend/app/services/scanner.py`: CSV/XLSX/JSON parsing, column kinds & semantic role detection (`date`, `revenue`/`amount`, `cost`, `category`/`product`/`region`, `customer_id`, `numeric_measure`), missing %, duplicates, summary stats, quality score.
  - `backend/app/ai/planner.py`: `LLMProvider` abstraction (Gemini, OpenAI, Anthropic, Local Ollama via env) + metadata-only prompt + Pydantic schema validation + 1 retry + deterministic column-aware rule-based fallback.
  - `backend/app/workflows/validator.py`: strict allowlist check against `APPROVED_REGISTRY`, edge checks, cycle detection (`networkx` / Kahn's), max-nodes limit, dependency rules (`forecast` requires `monthly_revenue`, etc.).
  - `backend/app/workflows/engine.py`: LangGraph `StateGraph` builder with `TypedDict` shared state, conditional routing after `clean`, SQLite/Postgres checkpointing, cancellation check, and per-node timing/status event callbacks.
  - `backend/app/analytics/*.py`: pure unit-testable functions for all 13 approved nodes (`validate`, `clean`, `monthly_revenue`, `profit`, `top_products`, `regional`, `trends`, `forecast` with rolling-origin CV & uncertainty intervals, `risk`, `customer_segmentation`, `retention`, `charts`, `report`) with zero hard-coded column names.
- **Verify:** `pytest backend/tests/`, `mypy`, `pylint`/ruff.

### Phase 2: REST + Real-Time API & Auth (Est. ~1 day)
- **Files to add:** `backend/app/api/{auth,datasets,workflows,runs,admin}.py`, `backend/app/services/{storage,worker,qa,rate_limit}.py`.
- **Endpoints:** Auth (`/register`, `/login`, `/refresh`, `/me`), Datasets (upload with size/MIME/parse check, list, detail, paginated preview, delete, profile, column-mapping override, `/plan`), Workflows (`/validate`, `/registry`), Runs (start background run, list, detail, results with query filters, `GET /events` SSE stream, cancel, `POST /ask` grounded strictly in stored results, `GET /report?format=pdf|xlsx|html`), Admin (audit logs, user role management, LLM settings).
- **Verify:** API integration tests covering auth, RBAC (`admin`, `analyst`, `viewer`), ownership isolation, upload rejection, SSE streaming, and Q&A grounding.

### Phase 3: Modern SaaS Frontend (Est. ~2 days)
- **Files to refactor/add in `frontend/`:** Fix `tsconfig.app.json` & ESLint rules; add `@tanstack/react-query`, `zustand`, `recharts`, `@xyflow/react`, Radix components, dark/light theme toggle, error boundaries, skeleton loaders, OpenAPI-generated strict TS client (zero `any`).
- **9 Views:** Auth, Dashboard Home, Datasets (drag-drop upload + virtualized/paginated preview), Dataset Profile & Column-Role Mapping Editor, Interactive React Flow Workflow Builder + Natural-Language prompt box, Live Run Monitor (SSE node statuses & logs), Interactive Results Dashboard (KPI deltas, actual-vs-forecast solid/dashed+band chart with model toggle & zoom/brush, model metrics table/bars, breakdown bar/donut/area/scatter/heatmap charts, risk panel, customer segmentation/retention tab, AI insights with citations & disclaimer, grounded Q&A chat, optional scenario simulator), Reports & Run Comparison, Settings/Admin (theme, LLM config, users, audit log).
- **Verify:** `npm run lint`, `npm run build` (strict TS), Vitest + RTL component tests.

### Phase 4: Server-Side Reports, Grounded Narrative, & Scenario Simulation (Est. ~0.5–1 day)
- **Files to add:** `backend/app/services/reporting/{pdf_report,xlsx_report,html_report}.py`, `backend/app/analytics/scenarios.py`.
- Multi-format report exports matching dashboard numbers + embedded matplotlib PNG charts + forecast intervals + methodology/limitations.
- Numeric-citation verifier for optional LLM narrative (strips/rejects any figure not present in stored computed JSON).
- Explicit deterministic scenario simulation (e.g., operating expense +10% impact on profit/margin).

### Phase 5: E2E Testing, Security Audit, Docker, & Docs (Est. ~1 day)
- **Files to add:** `Dockerfile.backend`, `Dockerfile.frontend`, `docker-compose.yml` (`db`, `api`, `web`), `.github/workflows/ci.yml`, `Makefile`, `scripts/seed.py`, Playwright E2E suite (`frontend/e2e/golden-path.spec.ts`), `docs/{ARCHITECTURE,DECISIONS,CHANGELOG_FROM_ORIGINAL}.md`, updated `README.md`.
- **Verify:** Full `pytest`, `mypy`, `npm run lint`, `npm run build`, `vitest`, Playwright golden-path E2E (`register -> upload -> plan -> run -> dashboard -> download report`), and `docker compose` config/build check.
