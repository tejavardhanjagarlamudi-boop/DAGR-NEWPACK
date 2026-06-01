# D.A.G.R. RISK Pack — Master Analytics Pipeline

> **ISO 5807 Process Diagram** | Direction: Top → Bottom | Lane-Tagged Steps
>
> *Unified engine for Performance, Risk, Attribution, and Forward-Looking Analytics*

---

## Symbol Legend

| Symbol | Name | Meaning |
|--------|------|---------|
| `( )` | Terminator | Start/End of process |
| `[ ]` | Process | Task or action step |
| `◇` | Decision | Branch with labeled exits (Yes/No) |
| `[[ ]]` | Subprocess | Logic defined in separate flowchart |
| `⌭` | Database | Table or persistent storage |
| `→` | Flow | Data/control passing between lanes |

---

## Analytics Domains (4-Domain Structure)

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│                              D.A.G.R. RISK PACK                                      │
├──────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                      │
│   ┌────────────────┐  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐     │
│   │  PERFORMANCE   │  │      RISK      │  │  ATTRIBUTION   │  │ FORWARD LOOK   │     │
│   │   ANALYTICS    │  │   ANALYTICS    │  │   ANALYTICS    │  │   ANALYTICS    │     │
│   ├────────────────┤  ├────────────────┤  ├────────────────┤  ├────────────────┤     │
│   │ TWRR, IRR      │  │ VaR, ES        │  │ Brinson        │  │ Ex-ante ER     │     │
│   │ CAGR, Alpha    │  │ Vol, TE, Beta  │  │ Sector Contrib │  │ Stress Tests   │     │
│   │ Active Return  │  │ Drawdown       │  │ Currency FX    │  │ Scenarios      │     │
│   └────────────────┘  └────────────────┘  └────────────────┘  └────────────────┘     │
│                                                                                      │
│   ┌──────────────────────────────────────────────────────────────────────────────┐   │
│   │  RISK-ADJUSTED METRICS: Sharpe | Sortino | Treynor | Info Ratio | Calmar    │   │
│   └──────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                      │
└──────────────────────────────────────────────────────────────────────────────────────┘
```

---

## Data Pipeline Summary

```
┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐
│  LANE 1  │──►│  LANE 2  │──►│  LANE 3  │──►│  LANE 4  │──►│  LANE 5  │──►│  LANE 6  │
│ SOURCES  │   │INGESTION │   │ DQ/CONF  │   │ UNIFIED  │   │ OUTPUTS  │   │ REPORTS  │
│          │   │          │   │          │   │ ANALYTICS│   │  (MART)  │   │          │
└──────────┘   └──────────┘   └──────────┘   └──────────┘   └──────────┘   └──────────┘
```

---

## Complete Flow (Lane-Tagged, Top-to-Bottom)

```
                         ┌─────────────┐
                         │   START     │
                         └──────┬──────┘
                                │
════════════════════════════════╪════════════════════════════════════════════════════
  LANE 1: SOURCES               │
════════════════════════════════╪════════════════════════════════════════════════════
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  [L1] Source Extracts         │
                 │                               │
                 │  • Positions (EOD snapshots)  │
                 │  • Prices (Bloomberg/Reuters) │
                 │  • Transactions (OMS/Custody) │
                 │  • FX Rates (WM 4pm fix)      │
                 │  • Corporate Actions          │
                 │  • Benchmarks (index returns) │
                 └───────────────┬───────────────┘
                                │
════════════════════════════════╪════════════════════════════════════════════════════
  LANE 2: INGESTION & RAW       │
════════════════════════════════╪════════════════════════════════════════════════════
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  [L2] I1: Load to RAW         │
                 │                               │
                 │  Method: Snowpipe / COPY INTO │
                 │  Mode: Append-only            │
                 │  Schema: On-read validation   │
                 └───────────────┬───────────────┘
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  ⌭ RAW Tables ⌭               │
                 │                               │
                 │  RAW_POSITIONS                │
                 │  RAW_PRICES                   │
                 │  RAW_TRANSACTIONS             │
                 │  RAW_FX                       │
                 │  RAW_CORP_ACTIONS             │
                 │  RAW_BENCHMARKS               │
                 └───────────────┬───────────────┘
                                │
════════════════════════════════╪════════════════════════════════════════════════════
  LANE 3: DATA QUALITY & CONFORMANCE
════════════════════════════════╪════════════════════════════════════════════════════
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  ◇ DQ1: Schema Valid? ◇       │
                 │                               │
                 │  Required columns present?    │
                 │  Data types parseable?        │
                 └───────────────┬───────────────┘
                          YES   │   NO
                         ┌──────┴──────┐
                         │             │
                         │             ▼
                         │    ┌────────────────────────┐
                         │    │ ⌭ Q1: RAW_QUARANTINE ⌭ │
                         │    │ (Schema validation     │
                         │    │  failures)             │
                         │    └────────────────────────┘
                         │
                         ▼
                 ┌───────────────────────────────┐
                 │  [L3] C1: Normalize IDs       │
                 │                               │
                 │  ISIN → Golden Record         │
                 │  Map CUSIP / SEDOL / Ticker   │
                 │  Handle ID changes from CAs   │
                 └───────────────┬───────────────┘
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  ◇ DQ2: Referential OK? ◇     │
                 │                               │
                 │  Foreign keys valid?          │
                 │  All facts → Security Master? │
                 └───────────────┬───────────────┘
                          YES   │   NO
                         ┌──────┴──────┐
                         │             │
                         │             ▼
                         │    ┌────────────────────────┐
                         │    │ ⌭ Q2: STG_QUARANTINE ⌭ │
                         │    │ (Orphan records,       │
                         │    │  unmapped instruments) │
                         │    └────────────────────────┘
                         │
                         ▼
                 ┌───────────────────────────────┐
                 │  [L3] C2: Conform Prices      │
                 │  *** OWNER OF PAF ***         │
                 │                               │
                 │  • Apply Price Adjustment     │
                 │    Factor (PAF) for:          │
                 │    - Stock splits             │
                 │    - Cash/stock dividends     │
                 │    - Mergers / spin-offs      │
                 │  • Forward-fill gaps (w/flag) │
                 │  • FX convert to base ccy     │
                 └───────────────┬───────────────┘
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  ⌭ INT_PRICES_CONFORMED ⌭     │
                 │  (Adjusted prices ready for   │
                 │   valuation; Return Engine    │
                 │   uses these directly)        │
                 └───────────────┬───────────────┘
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  [L3] C3: Conform Transactions│
                 │                               │
                 │  • Classify cashflow type:    │
                 │    - External (contrib/wdraw) │
                 │    - Internal (fees, income)  │
                 │  • Match settlements / dates  │
                 │  • Assign timing weight (w):  │
                 │    - SOD: w = 1.0             │
                 │    - MOD: w = 0.5             │
                 │    - EOD: w = 0.0             │
                 └───────────────┬───────────────┘
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  ⌭ INT_CASHFLOWS_WEIGHTED ⌭   │
                 └───────────────┬───────────────┘
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  ◇ DQ3: Prices Sane? ◇        │  ← NEW GATE
                 │                               │
                 │  • Not stale (≤ 3 days old)?  │
                 │  • No outliers (|Δ| < 25%)?   │
                 │  • Complete for all holdings? │
                 └───────────────┬───────────────┘
                          YES   │   NO
                         ┌──────┴──────┐
                         │             │
                         │             ▼
                         │    ┌────────────────────────┐
                         │    │ ⌭ Q3: PRICE_QUARANTINE │
                         │    │ (Stale / outlier       │
                         │    │  prices flagged)       │
                         │    │ → Alert + prior day    │
                         │    └────────────────────────┘
                         │
════════════════════════════════╪════════════════════════════════════════════════════
  LANE 4: RETURN ENGINE         │
════════════════════════════════╪════════════════════════════════════════════════════
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  [L4] V1: Build Daily         │
                 │       Valuations              │
                 │                               │
                 │  MV = Σ(Qty × Price × FX)     │
                 │                               │
                 │  Uses: INT_PRICES_CONFORMED   │
                 │  (Already PAF-adjusted)       │
                 └───────────────┬───────────────┘
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  ⌭ INT_VALUATIONS ⌭           │
                 └───────────────┬───────────────┘
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  ◇ R0: Large Flow? ◇          │
                 │                               │
                 │  |Net_CF| / MV_start ≥ 10%?   │
                 │  (Configurable threshold)     │
                 └───────────────┬───────────────┘
                          YES   │   NO
                         ┌──────┴──────┐
                         │             │
                         ▼             │
        ┌────────────────────────────┐ │
        │  [[ Sub-period Builder ]]  │ │
        │                            │ │
        │  Break at cashflow dates   │ │
        │  Create sub-periods:       │ │
        │   t₀→CF₁, CF₁→CF₂, ...    │ │
        └─────────────┬──────────────┘ │
                      │                │
                      ▼                │
        ┌────────────────────────────┐ │
        │  [[ Return per Sub-period]]│ │
        │                            │ │
        │  For each sub-period:      │ │
        │  R_i = (MV_end - MV_start) │ │
        │        / MV_start          │ │
        │  (No CF within sub-period) │ │
        └─────────────┬──────────────┘ │
                      │                │
                      └───────┬────────┘
                              │
                              ▼
                 ┌───────────────────────────────┐
                 │  [L4] SP-R2: Daily Return     │
                 │  (Modified Dietz)             │
                 │                               │
                 │  R = (MV_end - MV_start       │
                 │       - Net_CF)               │
                 │      ─────────────────────    │
                 │      MV_start + (w × Net_CF)  │
                 │                               │
                 │  Basis = MV_start + w·Net_CF  │
                 │  w = timing weight from C3    │
                 └───────────────┬───────────────┘
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  ⌭ INT_DAILY_RETURNS ⌭        │
                 └───────────────┬───────────────┘
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  ◇ DQ4: Returns Sane? ◇       │  ← NEW GATE
                 │                               │
                 │  |R_daily| < 50%?             │
                 │  (Flag, don't block pipeline) │
                 └───────────────┬───────────────┘
                          PASS  │   FLAG
                         ┌──────┴──────┐
                         │             │
                         │             ▼
                         │    ┌────────────────────────┐
                         │    │ ⌭ Q4: RETURNS_REVIEW ⌭ │
                         │    │ (Flagged for manual    │
                         │    │  review, not blocked)  │
                         │    └────────────────────────┘
                         │
                         ▼
                 ┌───────────────────────────────┐
                 │  [L4] SP-L1: Link Returns     │
                 │  (Geometric Chaining)         │
                 │                               │
                 │  R_cum = ∏(1 + Rᵢ) - 1        │
                 │                               │
                 │  Chain daily → MTD/QTD/YTD    │
                 └───────────────┬───────────────┘
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  ⌭ INT_LINKED_RETURNS ⌭       │
                 └───────────────┬───────────────┘
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  ◇ A1: Period ≥ 1 year? ◇     │
                 │                               │
                 │  GIPS: Do NOT annualize       │
                 │  periods < 1 year             │
                 └───────────────┬───────────────┘
                          YES   │   NO
                         ┌──────┴──────┐
                         │             │
                         ▼             │
        ┌────────────────────────────┐ │
        │  [L4] Annualize (CAGR)     │ │
        │                            │ │
        │  R_ann = (1+R)^(1/y) - 1   │ │
        └─────────────┬──────────────┘ │
                      │                │
                      └───────┬────────┘
                              │ (Keep cumulative return)
                              │
════════════════════════════════╪════════════════════════════════════════════════════
  LANE 5: MWRR & ATTRIBUTION    │
════════════════════════════════╪════════════════════════════════════════════════════
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  [L5] B1: Align Benchmark     │  ← MOVED BEFORE ALPHA/BETA
                 │       Series                  │
                 │                               │
                 │  • Calendar alignment         │
                 │  • Currency alignment         │
                 │  • Fill missing values        │
                 │  • Match to portfolio dates   │
                 └───────────────┬───────────────┘
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  ⌭ INT_BENCH_ALIGNED ⌭        │
                 └───────────────┬───────────────┘
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  [L5] SP-B2: Alpha/Beta       │
                 │                               │
                 │  Regression on aligned series:│
                 │  R_p - R_f = α + β(R_b - R_f) │
                 │                               │
                 │  β = Cov(Rp,Rb) / Var(Rb)     │
                 │  α = intercept (Jensen's)     │
                 └───────────────┬───────────────┘
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  [L5] Attribution (Brinson)   │
                 │                               │
                 │  • Allocation Effect          │
                 │  • Selection Effect           │
                 │  • Interaction Effect         │
                 │                               │
                 │  Uses: Aligned benchmark      │
                 │        Sector/asset weights   │
                 └───────────────┬───────────────┘
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  ⌭ INT_ATTRIBUTION ⌭          │
                 └───────────────┬───────────────┘
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  [L5] Build CF Schedule       │  ← NEW STEP BEFORE XIRR
                 │                               │
                 │  Dated cashflow schedule:     │
                 │  [(CF₁, Date₁), (CF₂, Date₂), │
                 │   ..., (MV_final, Date_end)]  │
                 │                               │
                 │  Include: Contributions,      │
                 │  Withdrawals, Final MV        │
                 └───────────────┬───────────────┘
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  [L5] SP-X1: Solve XIRR       │
                 │                               │
                 │  NPV(r) = Σ[CF_i/(1+r)^t_i]=0 │
                 │  t_i = (Date_i - Date_0)/365  │
                 │                               │
                 │  Solver: Newton-Raphson       │
                 │  Fallback: Brent's method     │
                 └───────────────┬───────────────┘
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  ⌭ INT_MWRR ⌭                 │
                 └───────────────┬───────────────┘
                                │
════════════════════════════════╪════════════════════════════════════════════════════
  LANE 6: MART & OUTPUT         │
════════════════════════════════╪════════════════════════════════════════════════════
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  [L6] M1: Publish to MART     │
                 │                               │
                 │  Fact Tables:                 │
                 │  ⌭ FCT_DAILY_RETURNS          │
                 │  ⌭ FCT_LINKED_RETURNS         │
                 │  ⌭ FCT_ATTRIBUTION            │
                 │  ⌭ FCT_MWRR                   │
                 │                               │
                 │  Dimension Tables:            │
                 │  DIM_PORTFOLIO                │
                 │  DIM_SECURITY                 │
                 │  DIM_BENCHMARK                │
                 │  DIM_DATE                     │
                 └───────────────┬───────────────┘
                                │
                                ▼
                 ┌───────────────────────────────┐
                 │  [L6] M2: Generate Reports    │
                 │                               │
                 │  • Performance summary        │
                 │  • Risk report                │
                 │  • Attribution decks          │
                 │  • Client statements          │
                 └───────────────┬───────────────┘
                                │
                                ▼
                         ┌─────────────┐
                         │     END     │
                         └─────────────┘
```

---

## Changes Made Based on Review

| Issue | Fix Applied |
|-------|-------------|
| **1. Missing Dietz weight** | Denominator now shows `MV_start + (w × Net_CF)` explicitly with "Basis = MV_start + w·Net_CF" |
| **2. Sub-period ambiguity** | Added `[[ Sub-period Builder ]]` and `[[ Return per Sub-period ]]` boxes with breakpoint logic |
| **3. PAF ownership unclear** | C2 Conform Prices is now marked `*** OWNER OF PAF ***`; V1 notes "Uses INT_PRICES_CONFORMED (Already PAF-adjusted)" |
| **4. Missing DQ3/DQ4 gates** | Added `◇ DQ3: Prices Sane? ◇` before V1 and `◇ DQ4: Returns Sane? ◇` after SP-R2 |
| **5. Output ordering** | B1 (Benchmark Alignment) moved before SP-B2 (Alpha/Beta); Added "Build CF Schedule" step before SP-X1 (XIRR) |

---

## Step Reference Index

| Step | Lane | Type | Description |
|------|------|------|-------------|
| S1 | 1 | Data I/O | Source extracts (positions, prices, transactions) |
| I1 | 2 | Process | Load to RAW (Snowpipe/COPY) |
| DQ1 | 3 | Decision | Schema validation |
| C1 | 3 | Process | Normalize identifiers (Golden Record) |
| DQ2 | 3 | Decision | Referential integrity check |
| C2 | 3 | Process | **Conform prices (PAF owner, gap fill, FX)** |
| C3 | 3 | Process | Conform transactions (classify, timing weight w) |
| **DQ3** | 3 | Decision | **Price sanity/staleness check (NEW)** |
| V1 | 4 | Process | Build daily valuations (uses adjusted prices) |
| R0 | 4 | Decision | Large flow check (sub-period break) |
| Sub-period | 4 | Subprocess | Break at CF dates, compute sub-period returns |
| SP-R2 | 4 | Subprocess | Compute daily return (Modified Dietz) |
| **DQ4** | 4 | Decision | **Return sanity check (NEW, flag-only)** |
| SP-L1 | 4 | Subprocess | Link returns (geometric) |
| A1 | 4 | Decision | Annualization (GIPS rule) |
| B1 | 5 | Process | **Align benchmark series (before alpha/beta)** |
| SP-B2 | 5 | Subprocess | Compute Alpha/Beta (on aligned series) |
| Attribution | 5 | Process | Brinson model |
| **CF Schedule** | 5 | Process | **Build dated cashflow schedule (NEW)** |
| SP-X1 | 5 | Subprocess | Solve XIRR (Newton/Brent) |
| M1 | 6 | Process | Publish to MART (FCT tables) |
| M2 | 6 | Document | Generate reports |

---

## Data Quality Gates Summary

| Gate | Location | Check | Fail Action |
|------|----------|-------|-------------|
| **DQ1** | RAW → STAGING | Required columns, data types | → Q1: RAW_QUARANTINE (block) |
| **DQ2** | STAGING → INT | Foreign keys to Security Master | → Q2: STG_QUARANTINE (block) |
| **DQ3** | Before Valuation | Price staleness ≤3 days, outliers <25%Δ | → Q3: PRICE_QUARANTINE (alert + fill) |
| **DQ4** | After Daily Return | |R_daily| < 50% | → Q4: RETURNS_REVIEW (flag, don't block) |

---

## Key Design Decisions

### PAF Ownership (Issue #3)

- **Owner:** C2: Conform Prices (Lane 3)
- **Consumer:** V1: Build Valuations uses `INT_PRICES_CONFORMED` directly
- **Rationale:** Single source of truth for adjusted prices; simpler debugging

### Sub-period Logic (Issue #2)

- **When:** Large flow (|CF| ≥ 10% of MV)
- **How:** Break at each CF date, compute return per sub-period (no CF within), then chain
- **Why:** Avoids Modified Dietz distortion from large mid-period flows

### DQ Gate Philosophy (Issue #4)

- **DQ1/DQ2:** Hard blocks — bad schema/orphan records must not proceed
- **DQ3:** Soft block — alert ops, use prior day price with staleness flag
- **DQ4:** Flag only — extreme returns reviewed manually, don't stop pipeline

---

## Subprocess Cross-Reference

| ID | Subprocess | Detailed Flowchart |
|----|------------|-------------------|
| SP-R2 | Compute Daily Return | [portfolio_returns.md §11b](portfolio_returns.md#11b-sp-r2-compute-daily-return) |
| SP-L1 | Link Returns (Geometric) | [portfolio_returns.md §11c](portfolio_returns.md#11c-sp-l1-link-returns-geometric) |
| SP-A1 | Annualize Return | [portfolio_returns.md §11d](portfolio_returns.md#11d-sp-a1-annualize-return) |
| SP-X1 | Solve XIRR | [portfolio_returns.md §5](portfolio_returns.md#5-extended-internal-rate-of-return-xirr) |
| SP-B2 | Compute Alpha/Beta | [portfolio_returns.md §7](portfolio_returns.md#7-alpha-risk-adjusted-excess-return) |

---

> **Version:** 2.0 | **Updated:** 2026-01-12 | **Review:** ChatGPT feedback incorporated
