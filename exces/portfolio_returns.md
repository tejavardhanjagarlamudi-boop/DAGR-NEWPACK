# Portfolio Return Calculations: Flowcharts & Formulas

> A comprehensive reference for calculating Absolute, HPR, TWRR, IRR, XIRR, CAGR, Alpha, and Ex-ante returns.

---

## Master Pipeline Overview

> For the complete swimlane diagram, see [draft_retruns_master.md](draft_retruns_master.md)

```
┌─────────┐   ┌──────────┐   ┌───────────┐   ┌────────────┐   ┌──────────┐   ┌─────────┐
│ SOURCES │──►│INGESTION │──►│ DQ GATES  │──►│  RETURNS   │──►│  MWRR &  │──►│  MART   │
│         │   │  (RAW)   │   │ (STAGING) │   │  ENGINE    │   │  ATTRIB  │   │ OUTPUT  │
└─────────┘   └──────────┘   └───────────┘   └────────────┘   └──────────┘   └─────────┘
     │             │              │               │               │              │
     ▼             ▼              ▼               ▼               ▼              ▼
 Positions     Snowpipe      Schema DQ       Corp Actions      XIRR          Reports
 Prices        COPY INTO     Ref Integ       Daily Return      Alpha/Beta    Dashboards
 Transactions                Quarantine      Link Returns      Attribution   FCT Tables
 FX Rates                                    Annualize
```

**Subprocess Flowcharts** (detailed below in sections):

- **SP-N1:** Apply Corporate Actions → See [Section 11a](#11a-sp-n1-apply-corporate-actions)
- **SP-R2:** Compute Daily Return → See [Section 11b](#11b-sp-r2-compute-daily-return)
- **SP-L1:** Link Returns (Geometric) → See [Section 11c](#11c-sp-l1-link-returns-geometric)
- **SP-X1:** Solve XIRR → See [Section 5: XIRR](#5-extended-internal-rate-of-return-xirr)
- **SP-B2:** Compute Alpha/Beta → See [Section 7: Alpha](#7-alpha-risk-adjusted-excess-return)

---

## 1. Absolute Return

**Definition:** Total gain/loss expressed as a percentage, without time consideration.

```
Formula: Absolute Return = (Ending Value - Beginning Value) / Beginning Value × 100
```

### Flowchart

```
┌─────────────────────────────────────────────────────────────────┐
│                      ABSOLUTE RETURN                            │
└─────────────────────────────────────────────────────────────────┘

                    ┌─────────────┐
                    │   START     │
                    └──────┬──────┘
                           │
                           ▼
              ┌────────────────────────┐
              │  INPUT: V_start 100USD       │
              │  (Beginning Value)     │
              └───────────┬────────────┘
                          │
                          ▼
              ┌────────────────────────┐
              │  INPUT: V_end 150USD         │
              │  (Ending Value)        │
              └───────────┬────────────┘
                          │
                          ▼
        ┌─────────────────────────────────────┐
        │  CALCULATE:                         │
        │  Gain = V_end - V_start 50USD             │
        └──────────────────┬──────────────────┘
                           │
                           ▼
        ┌─────────────────────────────────────┐
        │  CALCULATE:                         │
        │  Return = (Gain / V_start) × 100    │
        └──────────────────┬──────────────────┘
                           │
                           ▼
              ┌────────────────────────┐
              │  OUTPUT: Return (%)    │
              └───────────┬────────────┘
                          │
                          ▼
                    ┌─────────────┐
                    │     END     │
                    └─────────────┘
```

---

## 2. Holding Period Return (HPR)

**Definition:** Total return including capital gains AND income (dividends/interest).

```
Formula: HPR = (V_end + Income - V_start) / V_start
```

### Flowchart

```
┌─────────────────────────────────────────────────────────────────┐
│                  HOLDING PERIOD RETURN (HPR)                    │
└─────────────────────────────────────────────────────────────────┘

                    ┌─────────────┐
                    │   START     │
                    └──────┬──────┘
                           │
                           ▼
              ┌────────────────────────┐
              │  INPUT: V_start        │
              │  (Purchase Price +     │
              │   Commissions)         │
              └───────────┬────────────┘
                          │
                          ▼
              ┌────────────────────────┐
              │  INPUT: V_end          │
              │  (Current Fair Value)  │
              └───────────┬────────────┘
                          │
                          ▼
              ┌────────────────────────┐
              │  INPUT: Income         │
              │  (Dividends + Interest │
              │   received)            │
              └───────────┬────────────┘
                          │
                          ▼
        ┌─────────────────────────────────────┐
        │  CALCULATE:                         │
        │  Total_Value = V_end + Income       │
        └──────────────────┬──────────────────┘
                           │
                           ▼
        ┌─────────────────────────────────────┐
        │  CALCULATE:                         │
        │  HPR = (Total_Value - V_start)      │
        │        / V_start                    │
        └──────────────────┬──────────────────┘
                           │
                           ▼
              ┌────────────────────────┐
              │  OUTPUT: HPR           │
              └───────────┬────────────┘
                          │
                          ▼
                    ┌─────────────┐
                    │     END     │
                    └─────────────┘
```

---

## 3. Time-Weighted Rate of Return (TWRR)

**Definition:** Measures portfolio performance eliminating the effect of external cash flows. GIPS preferred metric for manager evaluation.

```
Formula: TWRR = [(1+R₁) × (1+R₂) × ... × (1+Rₙ)] - 1

Where each sub-period return Rᵢ = (V_end - V_start - CF) / (V_start + CF)
```

### Flowchart

```
┌─────────────────────────────────────────────────────────────────┐
│              TIME-WEIGHTED RATE OF RETURN (TWRR)                │
└─────────────────────────────────────────────────────────────────┘

                    ┌─────────────┐
                    │   START     │
                    └──────┬──────┘
                           │
                           ▼
              ┌────────────────────────┐
              │  INPUT: Date Range     │
              │  INPUT: All Cash Flows │
              │  INPUT: All Valuations │
              └───────────┬────────────┘
                          │
                          ▼
        ┌─────────────────────────────────────┐
        │  IDENTIFY: All external cash flow  │
        │  dates within the period           │
        └──────────────────┬──────────────────┘
                           │
                           ▼
        ┌─────────────────────────────────────┐
        │  DIVIDE: Total period into         │
        │  sub-periods at each cash flow     │
        └──────────────────┬──────────────────┘
                           │
                           ▼
              ┌────────────────────────┐
              │  SET: Cumulative = 1.0 │
              │  SET: i = 1            │
              └───────────┬────────────┘
                          │
                          ▼
                  ◆═══════════════◆
                 ╱                 ╲
                ╱  More sub-periods ╲
               ╱    to process?      ╲
               ╲     (i ≤ n)         ╱
                ╲                   ╱
                 ╲                 ╱
                  ◆═══════════════◆
                   │YES        │NO
                   ▼           │
   ┌───────────────────────────┐     │
   │  GET: V_start[i]          │     │
   │  GET: V_end[i]            │     │
   │  GET: CF[i] (cash flow)   │     │
   └─────────────┬─────────────┘     │
                 │                   │
                 ▼                   │
   ┌───────────────────────────┐     │
   │  CALCULATE sub-period:    │     │
   │  R[i] = (V_end[i] -       │     │
   │   (V_start[i] + CF[i]))   │     │
   │   / (V_start[i] + CF[i])  │     │
   └─────────────┬─────────────┘     │
                 │                   │
                 ▼                   │
   ┌───────────────────────────┐     │
   │  LINK geometrically:      │     │
   │  Cumulative = Cumulative  │     │
   │               × (1 + R[i])│     │
   └─────────────┬─────────────┘     │
                 │                   │
                 ▼                   │
   ┌───────────────────────────┐     │
   │       i = i + 1           │     │
   └─────────────┬─────────────┘     │
                 │                   │
                 └──────┬────────────┘
                        │
                        ▼
        ┌─────────────────────────────────────┐
        │  CALCULATE:                         │
        │  TWRR = Cumulative - 1              │
        └──────────────────┬──────────────────┘
                           │
                           ▼
              ┌────────────────────────┐
              │  OUTPUT: TWRR          │
              └───────────┬────────────┘
                          │
                          ▼
                    ┌─────────────┐
                    │     END     │
                    └─────────────┘
```

### Modified Dietz Approximation

```
┌─────────────────────────────────────────────────────────────────┐
│                      MODIFIED DIETZ                             │
└─────────────────────────────────────────────────────────────────┘

Formula: R = (V_end - V_start - ΣCF) / (V_start + Σ(CF × W))

Where Weight W = (Total Days - Days to CF) / Total Days

                    ┌─────────────┐
                    │   START     │
                    └──────┬──────┘
                           │
                           ▼
              ┌────────────────────────┐
              │  INPUT: V_start, V_end │
              │  INPUT: All CF[i]      │
              │  INPUT: Day[i] of CF   │
              │  INPUT: Total Days (T) │
              └───────────┬────────────┘
                          │
                          ▼
        ┌─────────────────────────────────────┐
        │  FOR each cash flow CF[i]:         │
        │    W[i] = (T - Day[i]) / T         │
        │    Weighted[i] = CF[i] × W[i]      │
        └──────────────────┬──────────────────┘
                           │
                           ▼
        ┌─────────────────────────────────────┐
        │  CALCULATE:                         │
        │  Numerator = V_end - V_start - ΣCF │
        │  Denominator = V_start + Σ(Weighted)│
        └──────────────────┬──────────────────┘
                           │
                           ▼
        ┌─────────────────────────────────────┐
        │  CALCULATE:                         │
        │  Modified_Dietz = Num / Denom       │
        └──────────────────┬──────────────────┘
                           │
                           ▼
                    ┌─────────────┐
                    │     END     │
                    └─────────────┘
```

---

## 4. Internal Rate of Return (IRR)

**Definition:** Discount rate that makes NPV of all cash flows equal to zero. Money-weighted return reflecting actual investor experience.

```
Formula: Σ [CF_t / (1+r)^t] = 0   (Solve for r iteratively)
```

### Flowchart

```
┌─────────────────────────────────────────────────────────────────┐
│                 INTERNAL RATE OF RETURN (IRR)                   │
└─────────────────────────────────────────────────────────────────┘

                    ┌─────────────┐
                    │   START     │
                    └──────┬──────┘
                           │
                           ▼
              ┌────────────────────────┐
              │  INPUT: Cash flows     │
              │  CF[0], CF[1]...CF[n]  │
              │  (equal periodic       │
              │   intervals assumed)   │
              └───────────┬────────────┘
                          │
                          ▼
        ┌─────────────────────────────────────┐
        │  CHECK: Sign changes in CF series  │
        │  (Descartes' Rule of Signs)        │
        └──────────────────┬──────────────────┘
                           │
                           ▼
                  ◆═══════════════◆
                 ╱                 ╲
                ╱  Sign changes     ╲
               ╱    > 1 ?            ╲
               ╲                     ╱
                ╲                   ╱
                 ╲                 ╱
                  ◆═══════════════◆
                   │YES        │NO
                   ▼           ▼
   ┌──────────────────┐  ┌────────────────────┐
   │  WARNING:        │  │  PROCEED with      │
   │  Multiple IRRs   │  │  single solution   │
   │  possible. Use   │  │                    │
   │  NPV instead.    │  │                    │
   └────────┬─────────┘  └─────────┬──────────┘
            │                      │
            └──────────┬───────────┘
                       │
                       ▼
        ┌─────────────────────────────────────┐
        │  SET: Initial guess r = 0.10       │
        │  SET: Tolerance = 0.0000001        │
        │  SET: Max iterations = 100         │
        └──────────────────┬──────────────────┘
                           │
                           ▼
   ┌──────────────────────────────────────────────┐
   │  ════════════ NEWTON-RAPHSON ═══════════════ │
   │                                              │
   │  CALCULATE:                                  │
   │    NPV(r) = Σ [CF[t] / (1+r)^t]             │
   │    NPV'(r) = Σ [-t × CF[t] / (1+r)^(t+1)]   │
   │                                              │
   │  UPDATE:                                     │
   │    r_new = r - (NPV / NPV')                  │
   └───────────────────────┬──────────────────────┘
                           │
                           ▼
                  ◆═══════════════◆
                 ╱                 ╲
                ╱  |NPV| < Tol?     ╲
               ╱   OR Max iter?      ╲
               ╲                     ╱
                ╲                   ╱
                 ╲                 ╱
                  ◆═══════════════◆
                   │YES        │NO
                   │           └──────┐
                   ▼                  │
              ┌────────────────────┐  │
              │  OUTPUT: r = IRR   │  │
              └───────────┬────────┘  │
                          │           │
                          ▼           │
                  ◆═══════════════◆   │
                 ╱                 ╲  │
                ╱  Converged?       ╲ │
               ╱                     ╲│
               ╲                     ╱│
                ╲                   ╱ │
                 ╲                 ╱  │
                  ◆═══════════════◆  │
                   │YES        │NO   │
                   ▼           ▼     │
                ┌──────┐  ┌─────────────────┐
                │ END  │  │ Try Brent's     │
                └──────┘  │ Method or       │
                          │ report #NUM!    │
                          └────────┬────────┘
                                   │
                                   └─► (Loop back)
```

---

## 5. Extended Internal Rate of Return (XIRR)

**Definition:** IRR for irregular cash flows using actual dates.

```
Formula: Σ [P_i / (1+r)^((d_i - d_1)/365)] = 0
```

### Flowchart

```
┌─────────────────────────────────────────────────────────────────┐
│            EXTENDED INTERNAL RATE OF RETURN (XIRR)              │
└─────────────────────────────────────────────────────────────────┘

                    ┌─────────────┐
                    │   START     │
                    └──────┬──────┘
                           │
                           ▼
              ┌────────────────────────┐
              │  INPUT: Cash flows     │
              │    P[1], P[2]...P[n]   │
              │  INPUT: Dates          │
              │    d[1], d[2]...d[n]   │
              └───────────┬────────────┘
                          │
                          ▼
        ┌─────────────────────────────────────┐
        │  VALIDATE:                          │
        │  - At least one +ve and one -ve CF  │
        │  - Dates in chronological order     │
        │  - First CF typically negative      │
        │    (initial investment)             │
        └──────────────────┬──────────────────┘
                           │
                           ▼
        ┌─────────────────────────────────────┐
        │  SET: d_1 = First date (reference)  │
        │  SET: Initial guess r = 0.10        │
        │  SET: Tolerance = 1e-7              │
        └──────────────────┬──────────────────┘
                           │
                           ▼
   ┌──────────────────────────────────────────────┐
   │  ═══════════ ITERATIVE SOLVER ══════════════ │
   │                                              │
   │  FOR each cash flow i:                       │
   │    t[i] = (d[i] - d_1) / 365                │
   │                                              │
   │  CALCULATE:                                  │
   │    f(r) = Σ [P[i] / (1+r)^t[i]]             │
   │                                              │
   │  CALCULATE derivative:                       │
   │    f'(r) = Σ [-t[i] × P[i] / (1+r)^(t[i]+1)]│
   │                                              │
   │  UPDATE:                                     │
   │    r_new = r - f(r) / f'(r)                  │
   └───────────────────────┬──────────────────────┘
                           │
                           ▼
                  ◆═══════════════◆
                 ╱                 ╲
                ╱  |f(r)| < Tol?    ╲
               ╱                     ╲
               ╲                     ╱
                ╲                   ╱
                 ╲                 ╱
                  ◆═══════════════◆
                   │YES        │NO
                   │           │
                   │    ┌──────┴──────┐
                   │    │ Iterations  │
                   │    │ < Max (100)?│
                   │    └──────┬──────┘
                   │          YES│NO
                   │           │  │
                   │           │  ▼
                   │           │ ┌──────────────┐
                   │           │ │ FALLBACK:    │
                   │           │ │ Brent Method │
                   │           │ └──────┬───────┘
                   │           │        │
                   │           └───►(loop)
                   ▼
              ┌────────────────────────┐
              │  OUTPUT: XIRR = r      │
              │  (annualized rate)     │
              └───────────┬────────────┘
                          │
                          ▼
                    ┌─────────────┐
                    │     END     │
                    └─────────────┘
```

---

## 6. Compound Annual Growth Rate (CAGR)

**Definition:** Smoothed annual growth rate over a multi-year period.

```
Formula: CAGR = (V_end / V_start)^(1/n) - 1

Where n = number of years
```

### Flowchart

```
┌─────────────────────────────────────────────────────────────────┐
│              COMPOUND ANNUAL GROWTH RATE (CAGR)                 │
└─────────────────────────────────────────────────────────────────┘

                    ┌─────────────┐
                    │   START     │
                    └──────┬──────┘
                           │
                           ▼
              ┌────────────────────────┐
              │  INPUT: V_start        │
              │  (Beginning Value)     │
              └───────────┬────────────┘
                          │
                          ▼
              ┌────────────────────────┐
              │  INPUT: V_end          │
              │  (Ending Value)        │
              └───────────┬────────────┘
                          │
                          ▼
              ┌────────────────────────┐
              │  INPUT: n              │
              │  (Number of Years)     │
              └───────────┬────────────┘
                          │
                          ▼
                  ◆═══════════════◆
                 ╱                 ╲
                ╱   n < 1 year?     ╲
               ╱                     ╲
               ╲                     ╱
                ╲                   ╱
                 ╲                 ╱
                  ◆═══════════════◆
                   │YES        │NO
                   ▼           ▼
   ┌──────────────────┐  ┌────────────────────────┐
   │  WARNING:        │  │  CALCULATE:            │
   │  Do NOT          │  │  Ratio = V_end/V_start │
   │  annualize       │  │                        │
   │  (GIPS rule)     │  │  CAGR = Ratio^(1/n) - 1│
   └────────┬─────────┘  └─────────┬──────────────┘
            │                      │
            ▼                      ▼
   ┌──────────────────┐   ┌────────────────────────┐
   │  OUTPUT: HPR     │   │  OUTPUT: CAGR (%)      │
   │  (no annualize)  │   │  annualized rate       │
   └────────┬─────────┘   └─────────┬──────────────┘
            │                       │
            └───────────┬───────────┘
                        │
                        ▼
                  ┌─────────────┐
                  │     END     │
                  └─────────────┘
```

---

## 7. Alpha (Risk-Adjusted Excess Return)

**Definition:** Excess return over benchmark, adjusted for systematic risk.

### 7a. Simple Active Return (Alpha)

```
Formula: α = R_portfolio - R_benchmark
```

### 7b. Jensen's Alpha (CAPM-based)

```
Formula: α = R_p - [R_f + β × (R_m - R_f)]

Where:
  R_p = Portfolio return
  R_f = Risk-free rate
  β   = Portfolio beta (systematic risk)
  R_m = Market return
```

### Flowchart

```
┌─────────────────────────────────────────────────────────────────┐
│                     ALPHA CALCULATION                           │
└─────────────────────────────────────────────────────────────────┘

                    ┌─────────────┐
                    │   START     │
                    └──────┬──────┘
                           │
                           ▼
                  ◆═══════════════◆
                 ╱                 ╲
                ╱  Risk-adjusted    ╲
               ╱   alpha needed?     ╲
               ╲   (Jensen's)        ╱
                ╲                   ╱
                 ╲                 ╱
                  ◆═══════════════◆
                   │YES        │NO
        ┌──────────┘           └──────────┐
        ▼                                 ▼
┌─────────────────────────┐    ┌─────────────────────────┐
│  INPUT: R_p (portfolio) │    │  INPUT: R_p (portfolio) │
│  INPUT: R_f (risk-free) │    │  INPUT: R_b (benchmark) │
│  INPUT: R_m (market)    │    └───────────┬─────────────┘
│  INPUT: β (beta)        │                │
└───────────┬─────────────┘                │
            │                              │
            ▼                              ▼
┌─────────────────────────┐    ┌─────────────────────────┐
│  CALCULATE:             │    │  CALCULATE:             │
│  Expected = R_f +       │    │  Active_Return =        │
│     β × (R_m - R_f)     │    │     R_p - R_b           │
└───────────┬─────────────┘    └───────────┬─────────────┘
            │                              │
            ▼                              │
┌─────────────────────────┐                │
│  CALCULATE:             │                │
│  Jensen_α = R_p -       │                │
│             Expected    │                │
└───────────┬─────────────┘                │
            │                              │
            ▼                              ▼
┌─────────────────────────┐    ┌─────────────────────────┐
│  OUTPUT: Jensen's Alpha │    │  OUTPUT: Active Return  │
│  (α > 0 = skill)        │    │  (Simple Alpha)         │
└───────────┬─────────────┘    └───────────┬─────────────┘
            │                              │
            └──────────────┬───────────────┘
                           │
                           ▼
                     ┌─────────────┐
                     │     END     │
                     └─────────────┘
```

### Beta Calculation (Required for Jensen's Alpha)

```
┌─────────────────────────────────────────────────────────────────┐
│                      BETA CALCULATION                           │
└─────────────────────────────────────────────────────────────────┘

  β = Covariance(R_p, R_m) / Variance(R_m)

  Recommended: 60-month rolling window of monthly returns
```

---

## 8. Ex-Ante Expected Returns

**Definition:** Forward-looking return forecasts based on historical data or factor models.

### Method A: Statistical (Rolling Mean / EWMA)

```
Rolling Mean: E[R] = (1/k) × Σ R_t   [over k periods]

EWMA: σ²_n = λ × σ²_(n-1) + (1-λ) × r²_(n-1)
      Where λ = 0.94 (daily) or 0.97 (monthly)
```

### Method B: Factor-Based / Black-Litterman

```
Implied Returns: Π = δ × Σ × w

Where:
  δ = Risk aversion coefficient
  Σ = Covariance matrix
  w = Market cap weights
```

### Flowchart

```
┌─────────────────────────────────────────────────────────────────┐
│                   EX-ANTE EXPECTED RETURNS                      │
└─────────────────────────────────────────────────────────────────┘

                    ┌─────────────┐
                    │   START     │
                    └──────┬──────┘
                           │
                           ▼
                  ◆═══════════════◆
                 ╱                 ╲
                ╱  Select Method    ╲
               ╱                     ╲
               ╲                     ╱
                ╲                   ╱
                 ╲                 ╱
                  ◆═══════════════◆
              ┌────┴────┐    ┌────┴────┐
              ▼         │    │         ▼
      ┌───────────┐     │    │    ┌───────────┐
      │ METHOD A  │     │    │    │ METHOD B  │
      │Statistical│     │    │    │Factor/BL  │
      └─────┬─────┘     │    │    └─────┬─────┘
            │           │    │          │
            ▼           │    │          ▼
┌─────────────────────┐ │    │ ┌─────────────────────┐
│ INPUT:              │ │    │ │ INPUT:              │
│ - Historical returns│ │    │ │ - Market cap weights│
│ - Window (36/60 mo) │ │    │ │ - Covariance matrix │
│ - Lambda (if EWMA)  │ │    │ │ - Factor loadings   │
└──────────┬──────────┘ │    │ └──────────┬──────────┘
           │            │    │            │
           ▼            │    │            ▼
  ◆═══════════════◆     │    │  ┌─────────────────────┐
 ╱                 ╲    │    │  │ CALCULATE:          │
╱  Use EWMA?        ╲   │    │  │ δ = (R_m - R_f)     │
╲                   ╱   │    │  │     / Var(R_m)      │
 ╲                 ╱    │    │  └──────────┬──────────┘
  ◆═══════════════◆     │    │             │
   │YES       │NO       │    │             ▼
   ▼          ▼         │    │  ┌─────────────────────┐
┌────────┐ ┌────────┐   │    │  │ CALCULATE:          │
│ Apply  │ │ Apply  │   │    │  │ Π = δ × Σ × w       │
│ EWMA   │ │ Rolling│   │    │  │ (Implied returns)   │
│ λ=0.94 │ │ Mean   │   │    │  └──────────┬──────────┘
└───┬────┘ └───┬────┘   │    │             │
    │          │        │    │             ▼
    └────┬─────┘        │    │  ◆═══════════════◆
         │              │    │ ╱                 ╲
         ▼              │    │╱  Have views?      ╲
┌─────────────────────┐ │    │╲  (Black-Litterman)╱
│ OUTPUT:             │ │    │ ╲                 ╱
│ E[R] forecast       │ │    │  ◆═══════════════◆
│ σ² volatility       │ │    │   │YES       │NO
└──────────┬──────────┘ │    │   ▼          │
           │            │    │ ┌──────────┐ │
           │            │    │ │Blend Π   │ │
           │            │    │ │with views│ │
           │            │    │ └────┬─────┘ │
           │            │    │      │       │
           │            │    │      └───┬───┘
           │            │    │          │
           │            │    │          ▼
           │            │    │ ┌─────────────────────┐
           │            │    │ │ OUTPUT:             │
           │            │    │ │ Expected Return     │
           │            │    │ │ vector              │
           │            │    │ └──────────┬──────────┘
           │            │    │            │
           └────────────┴────┴────────────┘
                             │
                             ▼
        ┌─────────────────────────────────────┐
        │  CRITICAL: Ensure Point-in-Time     │
        │  data used to avoid look-ahead bias │
        │  (use 30-90 day fundamental lag)    │
        └──────────────────┬──────────────────┘
                           │
                           ▼
                     ┌─────────────┐
                     │     END     │
                     └─────────────┘
```

---

## Quick Reference: Decision Matrix

| Question | Metric |
|----------|--------|
| How well did the **manager** perform? | TWRR |
| What was **my actual** return? | MWRR (IRR/XIRR) |
| What's the **smoothed annual** growth? | CAGR |
| Did the manager add **skill** vs. market? | Alpha (Jensen's) |
| What **might** returns be in the future? | Ex-Ante |

---

## Formula Summary Table

| Metric | Formula |
|--------|---------|
| **Absolute** | `(V_end - V_start) / V_start` |
| **HPR** | `(V_end + Income - V_start) / V_start` |
| **TWRR** | `∏(1 + Rᵢ) - 1` |
| **Modified Dietz** | `(V_end - V_start - ΣCF) / (V_start + Σ(CF × W))` |
| **IRR** | `Σ[CF_t / (1+r)^t] = 0` (solve for r) |
| **XIRR** | `Σ[P_i / (1+r)^((d_i-d_1)/365)] = 0` |
| **CAGR** | `(V_end / V_start)^(1/n) - 1` |
| **Simple Alpha** | `R_portfolio - R_benchmark` |
| **Jensen's Alpha** | `R_p - [R_f + β(R_m - R_f)]` |
| **EWMA Vol** | `σ²_n = λσ²_(n-1) + (1-λ)r²_(n-1)` |

---

---

## 9. BarraOne Performance Analytics Framework

> Based on MSCI BarraOne Analytics Guide and Performance Analytics Handbook (2025)

### 9a. Risk Decomposition Framework

BarraOne decomposes portfolio risk into systematic components:

```
┌─────────────────────────────────────────────────────────────────┐
│              BARRAONE RISK DECOMPOSITION                        │
└─────────────────────────────────────────────────────────────────┘

                    ┌─────────────────────┐
                    │   TOTAL RISK        │
                    │   (Std Dev)         │
                    └──────────┬──────────┘
                               │
            ┌──────────────────┼──────────────────┐
            ▼                  ▼                  ▼
   ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
   │  CURRENCY RISK  │ │ LOCAL MKT RISK  │ │ MKT/CURR        │
   │                 │ │                 │ │ INTERACTION     │
   └────────┬────────┘ └────────┬────────┘ └─────────────────┘
            │                   │
            │    ┌──────────────┼──────────────┐
            │    ▼              ▼              ▼
            │ ┌────────┐ ┌────────────┐ ┌────────────┐
            │ │ MARKET │ │  COMMON    │ │ SELECTION  │
            │ │ TIMING │ │  FACTOR    │ │ RISK       │
            │ │ RISK   │ │  RISK      │ │ (Specific) │
            │ └────────┘ └─────┬──────┘ └────────────┘
            │                  │
            │    ┌─────────────┼─────────────┐
            │    ▼             ▼             ▼
            │ ┌───────┐ ┌───────────┐ ┌───────────┐
            │ │ STYLE │ │ INDUSTRY  │ │ FACTOR    │
            │ │       │ │           │ │ INTERACT  │
            │ └───────┘ └───────────┘ └───────────┘
```

**Key Formulas:**

| Component | Definition |
|-----------|------------|
| **Market Timing Risk** | Risk from exposure to market (active beta) |
| **Selection Risk** | Non-factor, asset-specific risk |
| **Common Factor Risk** | Systematic sources (term structure, spreads, style) |
| **% Risk** | `Variance_component / Total_Variance × 100` |

> **Note:** Variance is additive; Standard Deviation is not. Use Variance columns to sum risk sources.

---

### 9b. Gross vs Net Return Calculation

BarraOne supports multiple transaction types in return calculation:

**Transaction Types:**

- Contributions (Cash Inflows)
- Withdrawals (Cash Outflows)  
- Management Fees
- Expenses
- Commission Payments
- Tax Payments

```
┌─────────────────────────────────────────────────────────────────┐
│            BARRAONE GROSS/NET RETURN (DAILY)                    │
└─────────────────────────────────────────────────────────────────┘

                    ┌─────────────┐
                    │   START     │
                    └──────┬──────┘
                           │
                           ▼
              ┌────────────────────────┐
              │  INPUT: MV_t (End MV)  │
              │  INPUT: MV_{t-1}       │
              │  INPUT: CF_c (contrib) │
              │  INPUT: CF_w (withdr)  │
              │  INPUT: Costs (fees,   │
              │         taxes, etc.)   │
              └───────────┬────────────┘
                          │
                          ▼
        ┌─────────────────────────────────────┐
        │  SET: Cashflow Weight (w)           │
        │                                     │
        │  w = 1.0  → Start of Day            │
        │  w = 0.5  → Middle of Day           │
        │  w = 0.0  → End of Day              │
        └──────────────────┬──────────────────┘
                           │
        ┌──────────────────┴──────────────────┐
        │                                     │
        ▼                                     ▼
┌───────────────────────┐        ┌───────────────────────┐
│   GROSS RETURN        │        │   NET RETURN          │
│                       │        │                       │
│        MV_t - MV_{t-1}│        │  MV_t - MV_{t-1}      │
│        - (CF_c - CF_w)│        │  - (CF_c - CF_w)      │
│  R_g = ───────────────│        │  - Costs              │
│        MV_{t-1} +     │        │  R_n = ───────────────│
│        (w_c×CF_c -    │        │        MV_{t-1} +     │
│         w_w×CF_w)     │        │        (w_c×CF_c -    │
│                       │        │         w_w×CF_w)     │
└───────────┬───────────┘        └───────────┬───────────┘
            │                                │
            └────────────┬───────────────────┘
                         │
                         ▼
                   ┌─────────────┐
                   │     END     │
                   └─────────────┘
```

**Cashflow Weight by Assumption:**

| Assumption | Weight (w) | Use Case |
|------------|------------|----------|
| Start of Day | 1.0 | Inflows included in denominator |
| Middle of Day | 0.5 | Modified Dietz standard |
| End of Day | 0.0 | Outflows excluded from denominator |

---

### 9c. Performance Attribution (Brinson Model)

BarraOne supports both Arithmetic and Geometric attribution:

```
┌─────────────────────────────────────────────────────────────────┐
│              BRINSON ATTRIBUTION EFFECTS                        │
└─────────────────────────────────────────────────────────────────┘

  TOTAL ACTIVE RETURN = ALLOCATION + SELECTION + INTERACTION

  ┌─────────────────────────────────────────────────────────────┐
  │                                                             │
  │  ┌─────────────┐   ┌─────────────┐   ┌─────────────────┐   │
  │  │ ALLOCATION  │ + │ SELECTION   │ + │ INTERACTION     │   │
  │  │ EFFECT      │   │ EFFECT      │   │ EFFECT          │   │
  │  └──────┬──────┘   └──────┬──────┘   └────────┬────────┘   │
  │         │                 │                   │             │
  │         ▼                 ▼                   ▼             │
  │  (w_p - w_b) ×     w_b × (R_p - R_b)   (w_p - w_b) ×       │
  │  (R_b,i - R_b)                          (R_p,i - R_b,i)    │
  │                                                             │
  └─────────────────────────────────────────────────────────────┘
```

**Arithmetic Attribution Formulas (per group i):**

| Effect | Formula |
|--------|---------|
| **Allocation** | `Q_alloc = (w_p,i - w_b,i) × (R_b,i - R_b)` |
| **Selection** | `Q_sel = w_b,i × (R_p,i - R_b,i)` |
| **Interaction** | `Q_int = (w_p,i - w_b,i) × (R_p,i - R_b,i)` |
| **Selection + Interaction** | `Q_sel+int = w_p,i × (R_p,i - R_b,i)` |

**Geometric Attribution Formulas:**

```
                        ┌ 1 + R_p,i ┐     ┌ 1 + R_b,i ┐
Q_geo_allocation = (w_p - w_b) × │ ───────── - 1 │ × │ ───────── │
                        └ 1 + R_b   ┘     └ 1 + R_b   ┘

                    ┌ 1 + R_p,i ┐     ┌ 1 + R_b,i ┐
Q_geo_selection = w_b × │ ───────── - 1 │ × │ ───────── │
                    └ 1 + R_b,i ┘     └ 1 + R_b   ┘
```

> **Note:** Geometric linking is required for multi-period attribution to ensure effects sum correctly.

---

### 9d. Return Impact Decomposition

BarraOne separates return impacts into distinct components:

```
┌─────────────────────────────────────────────────────────────────┐
│                 RETURN IMPACT LAYERS                            │
└─────────────────────────────────────────────────────────────────┘

  OFFICIAL RETURN → A (Transactional)
        │
        │ ─ Trading Impact ────────────────────────┐
        ▼                                          │
  HOLDINGS RETURN → B (Portfolio Source)           │
        │                                          │
        │ ─ Pricing Impact ────────────────────────┤
        ▼                                          │
  NO LOOK-THROUGH RETURN → C                       │
        │                                          │
        │ ─ Look-Through Impact ───────────────────┤
        ▼                                          │
  MODEL BASE RETURN → D                            │
                                                   │
  ◄────────────────────────────────────────────────┘
```

| Impact | Formula | Cause |
|--------|---------|-------|
| **Trading** | `R_trading = R_A - R_B` | Intra-day transaction prices ≠ EOD prices |
| **Pricing** | `R_pricing = R_B - R_C` | Portfolio vs benchmark price source diff |
| **Look-Through** | `R_LT = R_C - R_D` | Composites/futures vs constituents |

---

### 9e. Multi-Period Return Linking

BarraOne uses geometric linking for multi-period returns:

```
Cumulative Return = ∏(1 + R_t) - 1

                         n
Linked Return = [ ∏ (1 + R_i) ] - 1
                        i=1
```

**Annualization (GIPS-compliant):**

```
                                    252/n
R_annualized = (1 + R_cumulative)         - 1    [for daily]

                                    12/n
R_annualized = (1 + R_cumulative)        - 1     [for monthly]
```

> **GIPS Rule:** Do NOT annualize returns for periods less than 1 year.

---

## 10. Risk-Adjusted Performance Metrics

### Extended from BarraOne Analytics

| Metric | Formula | Interpretation |
|--------|---------|----------------|
| **Sharpe Ratio** | `(R_p - R_f) / σ_p` | Excess return per unit of total risk |
| **Treynor Ratio** | `(R_p - R_f) / β_p` | Excess return per unit of systematic risk |
| **Information Ratio** | `(R_p - R_b) / σ_active` | Active return per unit of tracking error |
| **Sortino Ratio** | `(R_p - MAR) / σ_downside` | Excess return per unit of downside risk |
| **M² (Modigliani)** | `(Sharpe × σ_m) + R_f` | Risk-adjusted return at market risk level |

### Tracking Error

```
                     ┌  1     n              ┐ 1/2
Tracking Error = TE = │ ─── × Σ (R_p,t - R_b,t - mean)² │
                     └ n-1   t=1             ┘
```

---

## Quick Reference: BarraOne Return Types

| Return Type | Description | Use Case |
|-------------|-------------|----------|
| **Transactional (A)** | Official return with transactions | Client reporting |
| **Portfolio Source (B)** | Holdings-based, no intra-day | Attribution base |
| **No Look-Through (C)** | Direct holdings only | Before decomposition |
| **Model Base (D)** | Full look-through | Factor analysis |

---

## 11. Subprocess Flowcharts (Master Pipeline Details)

> The following subprocesses are referenced in the Master Pipeline swimlane diagram.

---

### 11a. SP-N1: Apply Corporate Actions

Adjusts historical prices for stock splits, dividends, mergers, and spin-offs.

```
┌─────────────────────────────────────────────────────────────────┐
│              SP-N1: APPLY CORPORATE ACTIONS                     │
└─────────────────────────────────────────────────────────────────┘

                    ┌─────────────┐
                    │   START     │
                    └──────┬──────┘
                           │
                           ▼
              ┌────────────────────────┐
              │  INPUT: Raw Price      │
              │  INPUT: CA Schedule    │
              │  (splits, divs, etc.)  │
              └───────────┬────────────┘
                          │
                          ▼
                  ◇═══════════════◇
                 ╱                 ╲
                ╱  CA on this date? ╲
               ╱                     ╲
               ╲                     ╱
                ╲                   ╱
                 ╲                 ╱
                  ◇═══════════════◇
                   │YES        │NO
                   ▼           │
   ┌───────────────────────────┐     │
   │  IDENTIFY: CA Type        │     │
   │  - Stock Split (e.g. 2:1) │     │
   │  - Cash Dividend          │     │
   │  - Stock Dividend         │     │
   │  - Merger/Spin-off        │     │
   └─────────────┬─────────────┘     │
                 │                   │
                 ▼                   │
   ┌───────────────────────────┐     │
   │  CALCULATE: Price         │     │
   │  Adjustment Factor (PAF)  │     │
   │                           │     │
   │  Split: PAF = Old/New     │     │
   │  Div:   PAF = 1 - (D/P)   │     │
   └─────────────┬─────────────┘     │
                 │                   │
                 ▼                   │
   ┌───────────────────────────┐     │
   │  ADJUST: All prior prices │     │
   │  P_adj = P_raw × PAF      │     │
   └─────────────┬─────────────┘     │
                 │                   │
                 └──────┬────────────┘
                        │
                        ▼
              ┌────────────────────────┐
              │  OUTPUT: Adjusted      │
              │  Price Series          │
              └───────────┬────────────┘
                          │
                          ▼
                    ┌─────────────┐
                    │     END     │
                    └─────────────┘
```

**PAF Formulas:**

| Corporate Action | PAF Calculation |
|------------------|-----------------|
| Stock Split (m:n) | `PAF = n / m` (e.g., 2:1 split → PAF = 0.5) |
| Cash Dividend | `PAF = 1 - (Dividend / Price_exdiv)` |
| Stock Dividend | `PAF = 1 / (1 + StockDiv%)` |
| Reverse Split | `PAF = m / n` (e.g., 1:5 reverse → PAF = 5) |

---

### 11b. SP-R2: Compute Daily Return

Calculates single-period return accounting for external cash flows.

```
┌─────────────────────────────────────────────────────────────────┐
│              SP-R2: COMPUTE DAILY RETURN                        │
└─────────────────────────────────────────────────────────────────┘

                    ┌─────────────┐
                    │   START     │
                    └──────┬──────┘
                           │
                           ▼
              ┌────────────────────────┐
              │  INPUT: MV_start       │
              │  INPUT: MV_end         │
              │  INPUT: CF (cashflows) │
              │  INPUT: CF_timing      │
              │  (SOD/MOD/EOD)         │
              └───────────┬────────────┘
                          │
                          ▼
                  ◇═══════════════◇
                 ╱                 ╲
                ╱  Any cash flows?  ╲
               ╱                     ╲
               ╲                     ╱
                ╲                   ╱
                 ╲                 ╱
                  ◇═══════════════◇
                   │YES        │NO
                   ▼           ▼
   ┌──────────────────────┐  ┌──────────────────────┐
   │  SET: Weight (w)     │  │  CALCULATE:          │
   │                      │  │                      │
   │  SOD: w = 1.0        │  │  R = (MV_end -       │
   │  MOD: w = 0.5        │  │       MV_start)      │
   │  EOD: w = 0.0        │  │      / MV_start      │
   └──────────┬───────────┘  └──────────┬───────────┘
              │                         │
              ▼                         │
   ┌──────────────────────┐             │
   │  CALCULATE:          │             │
   │                      │             │
   │  Numerator =         │             │
   │    MV_end - MV_start │             │
   │    - Net_CF          │             │
   │                      │             │
   │  Denominator =       │             │
   │    MV_start +        │             │
   │    (w × Net_CF)      │             │
   │                      │             │
   │  R = Num / Denom     │             │
   └──────────┬───────────┘             │
              │                         │
              └───────────┬─────────────┘
                          │
                          ▼
                  ◇═══════════════◇
                 ╱                 ╲
                ╱  Denominator ≤ 0? ╲
               ╱                     ╲
               ╲                     ╱
                ╲                   ╱
                 ╲                 ╱
                  ◇═══════════════◇
                   │YES        │NO
                   ▼           │
   ┌──────────────────────┐    │
   │  ERROR: Negative     │    │
   │  denominator - flag  │    │
   │  for manual review   │    │
   └──────────┬───────────┘    │
              │                │
              └───────┬────────┘
                      │
                      ▼
              ┌────────────────────────┐
              │  OUTPUT: R_daily       │
              └───────────┬────────────┘
                          │
                          ▼
                    ┌─────────────┐
                    │     END     │
                    └─────────────┘
```

---

### 11c. SP-L1: Link Returns (Geometric)

Chains multiple sub-period returns into cumulative return using geometric linking.

```
┌─────────────────────────────────────────────────────────────────┐
│              SP-L1: LINK RETURNS (GEOMETRIC)                    │
└─────────────────────────────────────────────────────────────────┘

                    ┌─────────────┐
                    │   START     │
                    └──────┬──────┘
                           │
                           ▼
              ┌────────────────────────┐
              │  INPUT: Array of       │
              │  sub-period returns    │
              │  R[1], R[2], ... R[n]  │
              └───────────┬────────────┘
                          │
                          ▼
              ┌────────────────────────┐
              │  SET: Cumulative = 1.0 │
              │  SET: i = 1            │
              └───────────┬────────────┘
                          │
                          ▼
                  ◇═══════════════◇
                 ╱                 ╲
                ╱   i ≤ n ?         ╲
               ╱                     ╲
               ╲                     ╱
                ╲                   ╱
                 ╲                 ╱
                  ◇═══════════════◇
                   │YES        │NO
                   ▼           │
   ┌───────────────────────────┐     │
   │  MULTIPLY:                │     │
   │  Cumulative = Cumulative  │     │
   │              × (1 + R[i]) │     │
   └─────────────┬─────────────┘     │
                 │                   │
                 ▼                   │
   ┌───────────────────────────┐     │
   │       i = i + 1           │     │
   └─────────────┬─────────────┘     │
                 │                   │
                 └───► (loop back)   │
                                     │
              ┌──────────────────────┘
              │
              ▼
        ┌─────────────────────────────────────┐
        │  CALCULATE:                         │
        │  Linked_Return = Cumulative - 1     │
        └──────────────────┬──────────────────┘
                           │
                           ▼
              ┌────────────────────────┐
              │  OUTPUT: Linked_Return │
              │  (cumulative period)   │
              └───────────┬────────────┘
                          │
                          ▼
                    ┌─────────────┐
                    │     END     │
                    └─────────────┘

═══════════════════════════════════════════════════════════════════
FORMULA:    Linked_Return = ∏(1 + Rᵢ) - 1

EXAMPLE:    R₁ = 2%, R₂ = -1%, R₃ = 3%
            Linked = (1.02)(0.99)(1.03) - 1 = 4.04%

            Note: Arithmetic sum = 4%, geometric = 4.04%
═══════════════════════════════════════════════════════════════════
```

---

### 11d. SP-A1: Annualize Return

Converts cumulative return to annualized rate (GIPS-compliant).

```
┌─────────────────────────────────────────────────────────────────┐
│              SP-A1: ANNUALIZE RETURN                            │
└─────────────────────────────────────────────────────────────────┘

                    ┌─────────────┐
                    │   START     │
                    └──────┬──────┘
                           │
                           ▼
              ┌────────────────────────┐
              │  INPUT: R_cumulative   │
              │  INPUT: n (periods)    │
              │  INPUT: freq (D/M/Y)   │
              └───────────┬────────────┘
                          │
                          ▼
        ┌─────────────────────────────────────┐
        │  CALCULATE: Years held             │
        │                                    │
        │  If freq = Daily:  y = n / 252     │
        │  If freq = Monthly: y = n / 12     │
        │  If freq = Yearly:  y = n          │
        └──────────────────┬─────────────────┘
                           │
                           ▼
                  ◇═══════════════◇
                 ╱                 ╲
                ╱   y ≥ 1 year?     ╲
               ╱                     ╲
               ╲                     ╱
                ╲                   ╱
                 ╲                 ╱
                  ◇═══════════════◇
                   │YES        │NO
                   ▼           ▼
   ┌──────────────────────┐  ┌──────────────────────┐
   │  CALCULATE:          │  │  OUTPUT:             │
   │                      │  │  R_cumulative        │
   │  R_ann =             │  │  (Do NOT annualize   │
   │  (1+R_cum)^(1/y) - 1 │  │   per GIPS rule)     │
   └──────────┬───────────┘  └──────────┬───────────┘
              │                         │
              ▼                         │
   ┌──────────────────────┐             │
   │  OUTPUT: R_ann       │             │
   │  (annualized rate)   │             │
   └──────────┬───────────┘             │
              │                         │
              └───────────┬─────────────┘
                          │
                          ▼
                    ┌─────────────┐
                    │     END     │
                    └─────────────┘
```

---

## Quick Reference: BarraOne Return Types

| Return Type | Description | Use Case |
|-------------|-------------|----------|
| **Transactional (A)** | Official return with transactions | Client reporting |
| **Portfolio Source (B)** | Holdings-based, no intra-day | Attribution base |
| **No Look-Through (C)** | Direct holdings only | Before decomposition |
| **Model Base (D)** | Full look-through | Factor analysis |

---

> **Sources:**
>
> - NotebookLM Deep Research Reports on GIPS Standards, Performance Measurement, and Quantitative Methodologies (2026)
> - MSCI BarraOne Analytics Guide
> - MSCI BarraOne Performance Analytics Handbook (May 2025)
