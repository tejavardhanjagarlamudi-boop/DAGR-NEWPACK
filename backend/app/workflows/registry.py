"""Approved node registry and metadata catalog for safe LangGraph execution."""

from typing import Any, Callable, Dict, List

from backend.app.analytics.cleaning import node_clean, node_validate
from backend.app.analytics.customers import node_customer_segmentation, node_retention
from backend.app.analytics.descriptive import (
    node_monthly_revenue,
    node_profit,
    node_regional,
    node_top_products,
    node_trends,
)
from backend.app.analytics.forecasting import node_forecast
from backend.app.analytics.reporting import node_report
from backend.app.analytics.risk import node_risk
from backend.app.analytics.visualization import node_charts

NodeFn = Callable[[Dict[str, Any]], Dict[str, Any]]

APPROVED_REGISTRY: Dict[str, NodeFn] = {
    "validate": node_validate,
    "clean": node_clean,
    "monthly_revenue": node_monthly_revenue,
    "profit": node_profit,
    "top_products": node_top_products,
    "regional": node_regional,
    "trends": node_trends,
    "forecast": node_forecast,
    "risk": node_risk,
    "customer_segmentation": node_customer_segmentation,
    "retention": node_retention,
    "charts": node_charts,
    "report": node_report,
}

NODE_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "validate",
        "label": "Validate Dataset",
        "category": "preparation",
        "description": "Load raw CSV/XLSX/JSON file and inspect row counts, missing cells, and duplicates.",
        "depends_on": [],
        "required_roles": [],
    },
    {
        "id": "clean",
        "label": "Clean & Preprocess",
        "category": "preparation",
        "description": "Remove duplicates, parse dates, impute missing numeric measures, and normalize unknowns.",
        "depends_on": ["validate"],
        "required_roles": [],
    },
    {
        "id": "monthly_revenue",
        "label": "Time-Series Aggregation",
        "category": "descriptive",
        "description": "Aggregate primary measure into monthly series with MoM growth and peak stats.",
        "depends_on": ["clean"],
        "required_roles": ["date", "revenue"],
    },
    {
        "id": "profit",
        "label": "Profit & Margin",
        "category": "descriptive",
        "description": "Compute total revenue, cost, profit, and profit margin over time.",
        "depends_on": ["clean"],
        "required_roles": ["revenue", "cost"],
    },
    {
        "id": "top_products",
        "label": "Top Categories",
        "category": "diagnostic",
        "description": "Rank primary categories/products by revenue, profit, units, and share.",
        "depends_on": ["clean"],
        "required_roles": ["product", "revenue"],
    },
    {
        "id": "regional",
        "label": "Group & Correlation",
        "category": "diagnostic",
        "description": "Analyze secondary dimension share plus numeric correlation heatmap and scatter pairs.",
        "depends_on": ["clean"],
        "required_roles": ["revenue"],
    },
    {
        "id": "trends",
        "label": "Trend & Seasonality",
        "category": "diagnostic",
        "description": "Estimate linear monthly slope, R-squared, YoY growth, momentum, and seasonality.",
        "depends_on": ["monthly_revenue"],
        "required_roles": ["date", "revenue"],
    },
    {
        "id": "forecast",
        "label": "Rolling-Origin Forecast",
        "category": "predictive",
        "description": "Compare models via walk-forward CV, pick lowest MAE, and forecast with 95% intervals.",
        "depends_on": ["monthly_revenue"],
        "required_roles": ["date", "revenue"],
    },
    {
        "id": "risk",
        "label": "Risk & Anomalies",
        "category": "risk",
        "description": "Detect anomalous months via rolling z-score and Isolation Forest plus trend alerts.",
        "depends_on": ["monthly_revenue"],
        "required_roles": ["date", "revenue"],
    },
    {
        "id": "customer_segmentation",
        "label": "Customer Segmentation",
        "category": "diagnostic",
        "description": "Compute RFM scores and KMeans clusters across customer identifiers.",
        "depends_on": ["clean"],
        "required_roles": ["customer_id", "revenue"],
    },
    {
        "id": "retention",
        "label": "Customer Retention",
        "category": "diagnostic",
        "description": "Calculate repeat customer rate, cohort retention table, and inactivity risk.",
        "depends_on": ["clean"],
        "required_roles": ["customer_id", "date"],
    },
    {
        "id": "charts",
        "label": "Generate Charts",
        "category": "output",
        "description": "Render static PNG charts for reports and prepare visual payloads.",
        "depends_on": ["clean"],
        "required_roles": [],
    },
    {
        "id": "report",
        "label": "Prescriptive Summary",
        "category": "prescriptive",
        "description": "Compile rule-based decision-support recommendations grounded in computed metrics.",
        "depends_on": ["clean"],
        "required_roles": [],
    },
]

NODE_DEPENDENCIES: Dict[str, List[str]] = {
    item["id"]: list(item["depends_on"]) for item in NODE_CATALOG
}
