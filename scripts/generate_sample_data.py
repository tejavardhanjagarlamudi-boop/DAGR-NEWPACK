"""Generate three seeded synthetic datasets (Sales, Finance, Customers) for testing and demo."""

from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


def generate_sales_csv(out_path: Path, seed: int = 42) -> pd.DataFrame:
    """Generate synthetic 36-month electronics sales dataset with deliberate missing cells and duplicates."""
    rng = np.random.default_rng(seed)
    products = {
        "Laptop": (48000.0, 36500.0, 0.17),
        "Smartphone": (24000.0, 18500.0, 0.30),
        "Tablet": (21000.0, 15500.0, 0.13),
        "Smartwatch": (10500.0, 7200.0, 0.16),
        "Headphones": (4200.0, 2600.0, 0.24),
    }
    prod_names = list(products.keys())
    prod_probs = [products[p][2] for p in prod_names]
    regions = ["South", "North", "West", "East"]
    customers = [f"CUST-{i:04d}" for i in range(1, 401)]

    months = pd.date_range("2023-01-01", "2025-12-01", freq="MS")
    rows = []
    for m_idx, m_start in enumerate(months):
        season = 1.0 + 0.18 * np.sin(2 * np.pi * (m_start.month - 3) / 12.0)
        if m_start.month in (10, 11):
            season += 0.28
        trend = 1.0 + 0.008 * m_idx
        n_orders = int(rng.integers(48, 68) * (0.95 + 0.006 * m_idx))
        for _ in range(n_orders):
            prod = str(rng.choice(prod_names, p=prod_probs))
            base_rev, base_cost, _ = products[prod]
            qty = int(rng.integers(1, 5))
            noise = float(rng.normal(1.0, 0.08))
            rev = max(500.0, round(base_rev * qty * season * trend * noise / 2.2, 2))
            cost = max(300.0, round(base_cost * qty * season * trend * noise / 2.2, 2))
            day_offset = int(rng.integers(0, 28))
            rows.append({
                "Date": (m_start + pd.Timedelta(days=day_offset)).strftime("%Y-%m-%d"),
                "Product": prod,
                "Quantity": qty,
                "Revenue": rev,
                "Cost": cost,
                "Customer_ID": str(rng.choice(customers)),
                "Region": str(rng.choice(regions)),
            })

    df = pd.DataFrame(rows)
    # Inject deliberate defects for cleaning demonstration
    miss_rev_idx = rng.choice(len(df), size=15, replace=False)
    df.loc[miss_rev_idx, "Revenue"] = np.nan
    miss_reg_idx = rng.choice(len(df), size=10, replace=False)
    df.loc[miss_reg_idx, "Region"] = np.nan
    dup_rows = df.sample(n=12, random_state=seed)
    df = pd.concat([df, dup_rows], ignore_index=True)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)
    return df


def generate_finance_csv(out_path: Path, seed: int = 7) -> pd.DataFrame:
    """Generate synthetic 36-month finance dataset (Date, Revenue, Cost, Department) with 1 anomaly."""
    rng = np.random.default_rng(seed)
    months = pd.date_range("2023-01-01", "2025-12-01", freq="MS")
    depts = ["Enterprise", "SMB", "Channel", "Services"]
    rows = []
    for idx, m_start in enumerate(months):
        base = 920000.0 + idx * 9500.0 + 75000.0 * np.sin(2 * np.pi * m_start.month / 12.0)
        if m_start.strftime("%Y-%m") == "2024-02":
            base *= 1.48  # Deliberate anomaly spike for risk detection
        rev = round(float(base + rng.normal(0, 22000.0)), 2)
        cost = round(float(rev * rng.uniform(0.68, 0.76)), 2)
        rows.append({
            "Date": m_start.strftime("%Y-%m-%d"),
            "Revenue": rev,
            "Cost": cost,
            "Department": depts[idx % len(depts)],
        })

    df = pd.DataFrame(rows)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)
    return df


def generate_customers_csv(out_path: Path, seed: int = 99) -> pd.DataFrame:
    """Generate synthetic 24-month customer transactions dataset (no Cost, Product, or Region)."""
    rng = np.random.default_rng(seed)
    customers = [f"C-{i:04d}" for i in range(1, 181)]
    months = pd.date_range("2024-01-01", "2025-12-01", freq="MS")
    rows = []
    for m_idx, m_start in enumerate(months):
        active_pool = customers[: min(len(customers), 40 + m_idx * 7)]
        n_txns = int(rng.integers(38, 62))
        for _ in range(n_txns):
            cust = str(rng.choice(active_pool))
            # Make early customers lower frequency after month 15 to create inactive cohorts
            if int(cust.split("-")[1]) <= 30 and m_idx > 16 and rng.random() < 0.85:
                continue
            spend = round(float(rng.lognormal(mean=7.4, sigma=0.55)), 2)
            day = int(rng.integers(0, 28))
            rows.append({
                "Customer_ID": cust,
                "Order_Date": (m_start + pd.Timedelta(days=day)).strftime("%Y-%m-%d"),
                "Spend": spend,
            })

    df = pd.DataFrame(rows)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)
    return df


def generate_all(output_dir: Path | None = None) -> dict[str, Path]:
    """Generate all three synthetic sample datasets."""
    target_dir = output_dir or (ROOT_DIR / "data" / "samples")
    sales_path = target_dir / "Company_Sales.csv"
    finance_path = target_dir / "Company_Finance.csv"
    customers_path = target_dir / "Company_Customers.csv"

    generate_sales_csv(sales_path)
    generate_finance_csv(finance_path)
    generate_customers_csv(customers_path)
    return {
        "sales": sales_path,
        "finance": finance_path,
        "customers": customers_path,
    }


if __name__ == "__main__":
    paths = generate_all()
    for name, p in paths.items():
        print(f"Generated synthetic {name} dataset: {p}")
