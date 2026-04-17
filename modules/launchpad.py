"""
Launchpad Module
Guided onboarding, industry starter templates, and refresh alert helpers.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd


TEMPLATE_CATALOG: Dict[str, Dict[str, str]] = {
    "retail": {
        "label": "Retail & eCommerce",
        "domain": "Sales Analytics",
        "summary": "Track revenue, category performance, channel mix, and margin quality.",
    },
    "finance": {
        "label": "Finance & FP&A",
        "domain": "Financial Performance",
        "summary": "Monitor budget variance, cost centers, and profitability by business unit.",
    },
    "operations": {
        "label": "Operations & Supply Chain",
        "domain": "Operational Excellence",
        "summary": "Measure throughput, defects, downtime, and on-time delivery.",
    },
}


def get_industry_templates() -> Dict[str, Dict[str, str]]:
    """Return supported industry templates."""
    return TEMPLATE_CATALOG


def generate_template_dataset(template_key: str, rows: int = 500, seed: int = 42) -> pd.DataFrame:
    """Generate a realistic starter dataset for the selected template."""
    rows = max(50, int(rows))
    rng = np.random.default_rng(seed)

    if template_key == "retail":
        dates = pd.date_range(start="2025-01-01", periods=rows, freq="D")
        revenue = np.clip(rng.normal(1800, 520, rows), 50, None).round(2)
        discount = rng.choice([0.00, 0.05, 0.10, 0.15, 0.20], rows, p=[0.45, 0.25, 0.17, 0.09, 0.04])
        cogs = (revenue * rng.uniform(0.45, 0.78, rows)).round(2)
        net_revenue = (revenue * (1 - discount)).round(2)
        profit = (net_revenue - cogs).round(2)

        return pd.DataFrame(
            {
                "Order Date": dates,
                "Region": rng.choice(["MENA", "Europe", "North America", "APAC"], rows),
                "Channel": rng.choice(["Online", "Store", "Distributor"], rows, p=[0.55, 0.3, 0.15]),
                "Category": rng.choice(["Electronics", "Fashion", "Home", "Beauty"], rows),
                "Customer Segment": rng.choice(["Consumer", "SMB", "Enterprise"], rows, p=[0.65, 0.25, 0.10]),
                "Quantity": rng.integers(1, 8, rows),
                "Revenue": revenue,
                "Discount Rate": discount,
                "COGS": cogs,
                "Net Revenue": net_revenue,
                "Profit": profit,
            }
        )

    if template_key == "finance":
        dates = pd.date_range(start="2025-01-01", periods=rows, freq="D")
        budget = np.clip(rng.normal(150000, 35000, rows), 20000, None).round(2)
        actual = (budget * rng.normal(1.0, 0.12, rows)).round(2)
        variance = (actual - budget).round(2)
        variance_pct = np.where(budget != 0, (variance / budget) * 100, 0).round(2)

        return pd.DataFrame(
            {
                "Report Date": dates,
                "Business Unit": rng.choice(["Core", "Digital", "Services", "International"], rows),
                "Department": rng.choice(["Finance", "Sales", "Operations", "People"], rows),
                "Cost Center": rng.choice(["CC-100", "CC-210", "CC-330", "CC-450"], rows),
                "Account Type": rng.choice(["Revenue", "Expense", "COGS", "OPEX"], rows, p=[0.35, 0.30, 0.20, 0.15]),
                "Budget": budget,
                "Actual": actual,
                "Variance": variance,
                "Variance %": variance_pct,
                "Cash Position": np.clip(rng.normal(950000, 150000, rows), 100000, None).round(2),
            }
        )

    if template_key == "operations":
        dates = pd.date_range(start="2025-01-01", periods=rows, freq="D")
        produced = rng.integers(350, 1400, rows)
        defective = np.clip((produced * rng.uniform(0.005, 0.07, rows)).astype(int), 0, None)
        downtime = np.clip(rng.normal(42, 17, rows), 0, None).round(1)
        on_time_pct = np.clip(rng.normal(94, 4.2, rows), 70, 100).round(2)
        throughput = np.where(downtime > 0, (produced / (downtime + 1)).round(2), produced)

        return pd.DataFrame(
            {
                "Event Date": dates,
                "Plant": rng.choice(["Plant A", "Plant B", "Plant C"], rows),
                "Line": rng.choice(["Line 1", "Line 2", "Line 3", "Line 4"], rows),
                "Shift": rng.choice(["Morning", "Evening", "Night"], rows),
                "Units Produced": produced,
                "Units Defective": defective,
                "Downtime Minutes": downtime,
                "Throughput": throughput,
                "On-Time Delivery %": on_time_pct,
                "Maintenance Cost": np.clip(rng.normal(2200, 700, rows), 200, None).round(2),
            }
        )

    # Safe fallback to retail
    return generate_template_dataset("retail", rows=rows, seed=seed)


def _first_existing(df: pd.DataFrame, candidates: List[str]) -> Optional[str]:
    cols = {c.lower(): c for c in df.columns}
    for key in candidates:
        for lc, original in cols.items():
            if key in lc:
                return original
    return None


def build_template_blueprint(df: pd.DataFrame, template_key: str) -> Dict[str, Any]:
    """Build a persona-ready dashboard blueprint for a chosen template."""
    catalog = get_industry_templates()
    meta = catalog.get(template_key, catalog["retail"])

    date_col = _first_existing(df, ["date", "report"])
    revenue_col = _first_existing(df, ["revenue", "actual", "units produced"])
    profit_col = _first_existing(df, ["profit", "variance", "throughput"])
    category_col = _first_existing(df, ["category", "department", "line"])
    region_col = _first_existing(df, ["region", "plant", "business unit"])

    kpis: List[Dict[str, str]] = []
    if revenue_col:
        kpis.append(
            {
                "name": f"Total {revenue_col}",
                "dna": f"df['{revenue_col}'].sum()",
                "lineage": f"Sum of {revenue_col}",
            }
        )
    if profit_col:
        kpis.append(
            {
                "name": f"Total {profit_col}",
                "dna": f"df['{profit_col}'].sum()",
                "lineage": f"Sum of {profit_col}",
            }
        )
    if region_col:
        kpis.append(
            {
                "name": f"Unique {region_col}",
                "dna": f"df['{region_col}'].nunique()",
                "lineage": f"Distinct count of {region_col}",
            }
        )
    kpis.append({"name": "Total Records", "dna": "len(df)", "lineage": "Row count"})

    visuals: List[Dict[str, Any]] = []
    if date_col and revenue_col:
        visuals.append(
            {
                "title": f"{revenue_col} Trend",
                "type": "line",
                "columns": [date_col, revenue_col],
                "insight": "Trend over time",
            }
        )
    if category_col and revenue_col:
        visuals.append(
            {
                "title": f"{revenue_col} by {category_col}",
                "type": "bar",
                "columns": [category_col, revenue_col],
                "insight": "Category/department contribution",
            }
        )
    if region_col and profit_col:
        visuals.append(
            {
                "title": f"{profit_col} by {region_col}",
                "type": "bar",
                "columns": [region_col, profit_col],
                "insight": "Performance by region or business unit",
            }
        )
    if revenue_col:
        visuals.append(
            {
                "title": f"{revenue_col} Distribution",
                "type": "box",
                "columns": [revenue_col],
                "insight": "Outliers and spread",
            }
        )

    if not visuals:
        visuals = [
            {
                "title": "Record Distribution",
                "type": "bar",
                "columns": [df.columns[0], df.columns[0]],
                "insight": "Fallback distribution",
            }
        ]

    manager_visuals = [v for v in visuals if v["type"] in ("line", "bar")] or visuals[:2]
    analyst_visuals = visuals
    employee_visuals = [v for v in visuals if v["type"] == "bar"][:2] or visuals[:1]

    return {
        "domain": meta["domain"],
        "manager_view": {
            "summary": meta["summary"],
            "kpis": kpis[:4],
            "visuals": manager_visuals,
        },
        "analyst_view": {
            "summary": "Detailed breakdown for analysis and diagnostics.",
            "kpis": kpis,
            "visuals": analyst_visuals,
        },
        "employee_view": {
            "summary": "Operational snapshot and day-to-day execution metrics.",
            "kpis": kpis[:2],
            "visuals": employee_visuals,
        },
        "dashboard_layout": {
            "manager_view": {"summary": "Executive summary", "visuals": manager_visuals},
            "analyst_view": {"summary": "Analytical deep dive", "visuals": analyst_visuals},
            "employee_view": {"summary": "Operational pulse", "visuals": employee_visuals},
        },
    }


def summarize_onboarding_status(session_state: Dict[str, Any]) -> Dict[str, Any]:
    """Return quick onboarding progress and the next recommended action."""
    steps = [
        {
            "id": "data",
            "label": "Connect data source (or load a template).",
            "done": session_state.get("raw_data") is not None,
        },
        {
            "id": "pipeline",
            "label": "Run Smart Pipeline to clean and validate data.",
            "done": session_state.get("cleaned_data") is not None,
        },
        {
            "id": "dashboard",
            "label": "Open Insights Hub and review your first KPI dashboard.",
            "done": (session_state.get("cleaned_data") is not None),
        },
    ]

    completed = sum(1 for s in steps if s["done"])
    progress = int((completed / len(steps)) * 100)
    next_step = next((s["label"] for s in steps if not s["done"]), "Onboarding complete.")

    return {
        "steps": steps,
        "completed": completed,
        "total": len(steps),
        "progress_pct": progress,
        "next_step": next_step,
    }


def detect_refresh_alerts(
    previous_df: Optional[pd.DataFrame],
    current_df: Optional[pd.DataFrame],
    row_change_alert_pct: float = 20.0,
    null_change_alert_pct: float = 10.0,
) -> List[Dict[str, Any]]:
    """
    Detect meaningful refresh anomalies and return alert objects.
    """
    alerts: List[Dict[str, Any]] = []

    if current_df is None or current_df.empty:
        alerts.append(
            {
                "severity": "critical",
                "title": "Refresh returned no data",
                "message": "Latest refresh produced an empty dataset.",
            }
        )
        return alerts

    if previous_df is None or previous_df.empty:
        return alerts

    prev_rows = len(previous_df)
    curr_rows = len(current_df)
    change_pct = abs(curr_rows - prev_rows) / max(prev_rows, 1) * 100.0
    if change_pct >= row_change_alert_pct:
        direction = "increased" if curr_rows > prev_rows else "decreased"
        alerts.append(
            {
                "severity": "warning",
                "title": "Row count changed significantly",
                "message": (
                    f"Rows {direction} from {prev_rows:,} to {curr_rows:,} "
                    f"({change_pct:.1f}% change)."
                ),
            }
        )

    prev_cols = set(previous_df.columns)
    curr_cols = set(current_df.columns)
    added = sorted(curr_cols - prev_cols)
    removed = sorted(prev_cols - curr_cols)
    if added or removed:
        alerts.append(
            {
                "severity": "warning",
                "title": "Schema change detected",
                "message": f"Added: {added[:5]} | Removed: {removed[:5]}",
            }
        )

    common_cols = [c for c in current_df.columns if c in previous_df.columns]
    if common_cols:
        prev_null_pct = float(previous_df[common_cols].isna().mean().mean() * 100.0)
        curr_null_pct = float(current_df[common_cols].isna().mean().mean() * 100.0)
        null_delta = curr_null_pct - prev_null_pct
        if null_delta >= null_change_alert_pct:
            alerts.append(
                {
                    "severity": "warning",
                    "title": "Data quality drop",
                    "message": (
                        f"Average null rate rose from {prev_null_pct:.1f}% "
                        f"to {curr_null_pct:.1f}% (delta {null_delta:.1f}%)."
                    ),
                }
            )

    return alerts
