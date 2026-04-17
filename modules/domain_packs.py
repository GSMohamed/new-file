"""
Domain Packs
============
Predefined business packs that add focused KPIs, rules, and dashboard hints.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict, List

import numpy as np
import pandas as pd


DOMAIN_PACKS: Dict[str, Dict[str, Any]] = {
    "generic": {
        "title": "Generic BI",
        "description": "Balanced KPIs and health checks for mixed datasets.",
        "kpis": [
            {"id": "row_count", "label": "Rows", "agg": "rows", "format": "number"},
            {"id": "numeric_cols", "label": "Numeric Columns", "agg": "numeric_cols", "format": "number"},
            {"id": "completeness", "label": "Completeness", "agg": "completeness", "format": "percent"},
        ],
        "sections": ["KPI Overview", "Quality Trends", "Top Dimensions"],
        "rules": [
            "Flag missing-rate above 12%.",
            "Flag duplicate-rate above 5%.",
            "Prefer trend charts only when numeric columns exceed one.",
        ],
    },
    "finance": {
        "title": "Finance Pack",
        "description": "KPIs and alerts tuned for revenue, cost, margin, and risk.",
        "kpis": [
            {"id": "revenue_sum", "label": "Total Revenue", "agg": "sum", "format": "currency", "keywords": ["revenue", "sales", "income", "amount"]},
            {"id": "cost_sum", "label": "Total Cost", "agg": "sum", "format": "currency", "keywords": ["cost", "expense", "spend"]},
            {"id": "profit_sum", "label": "Total Profit", "agg": "sum", "format": "currency", "keywords": ["profit", "margin_amount", "net_income"]},
            {"id": "margin_avg", "label": "Avg Margin", "agg": "mean", "format": "percent", "keywords": ["margin", "gross_margin", "profit_margin"]},
        ],
        "sections": ["P&L Snapshot", "Liquidity & Risk", "Cost Drivers"],
        "rules": [
            "Flag negative average margin as critical.",
            "Highlight cost spikes above historical average.",
            "Prioritize revenue/cost/profit columns in top cards.",
        ],
    },
    "sales": {
        "title": "Sales Pack",
        "description": "Pipeline, conversion, deal quality, and target progress.",
        "kpis": [
            {"id": "sales_sum", "label": "Total Sales", "agg": "sum", "format": "currency", "keywords": ["sales", "revenue", "gmv", "amount"]},
            {"id": "avg_deal", "label": "Average Deal Size", "agg": "mean", "format": "currency", "keywords": ["deal", "ticket", "amount", "price", "value"]},
            {"id": "conversion", "label": "Conversion Rate", "agg": "mean", "format": "percent", "keywords": ["conversion", "win_rate", "close_rate"]},
            {"id": "customers", "label": "Unique Customers", "agg": "nunique", "format": "number", "keywords": ["customer", "client", "account", "buyer"]},
        ],
        "sections": ["Pipeline Health", "Channel Performance", "Sales Velocity"],
        "rules": [
            "Flag conversion below 10% as warning.",
            "Prioritize sales and deal-size KPIs.",
            "Track unique customers as a growth coverage signal.",
        ],
    },
}


def list_domain_packs() -> Dict[str, Dict[str, Any]]:
    return DOMAIN_PACKS


def get_pack_title(pack_id: str) -> str:
    return DOMAIN_PACKS.get(pack_id, DOMAIN_PACKS["generic"])["title"]


def get_pack_description(pack_id: str) -> str:
    return DOMAIN_PACKS.get(pack_id, DOMAIN_PACKS["generic"])["description"]


def get_pack_options() -> List[str]:
    return list(DOMAIN_PACKS.keys())


def get_pack_rules(pack_id: str) -> List[str]:
    return list(DOMAIN_PACKS.get(pack_id, DOMAIN_PACKS["generic"]).get("rules", []))


def resolve_pack_from_domain(domain_info: Dict[str, Any] | None) -> str:
    if not domain_info:
        return "generic"
    value = str(domain_info.get("domain", "")).lower()
    if any(k in value for k in ("finance", "bank", "fintech", "account", "insurance")):
        return "finance"
    if any(k in value for k in ("sales", "retail", "commerce", "crm", "marketing")):
        return "sales"
    return "generic"


def _find_numeric_column(df: pd.DataFrame, keywords: List[str]) -> str | None:
    numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    lowered = [(c, c.lower()) for c in numeric_cols]
    for kw in keywords:
        kw = kw.lower()
        for col, col_lower in lowered:
            if kw in col_lower:
                return col
    return numeric_cols[0] if numeric_cols else None


def _find_any_column(df: pd.DataFrame, keywords: List[str]) -> str | None:
    lowered = [(c, c.lower()) for c in df.columns]
    for kw in keywords:
        kw = kw.lower()
        for col, col_lower in lowered:
            if kw in col_lower:
                return col
    return None


def _format_value(value: Any, style: str) -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "N/A"
    if style == "currency":
        return f"${float(value):,.2f}"
    if style == "percent":
        value = float(value)
        if value > 1:
            return f"{value:.2f}%"
        return f"{value * 100:.2f}%"
    if style == "number":
        try:
            return f"{float(value):,.0f}"
        except Exception:
            return str(value)
    return str(value)


def _compute_metric(df: pd.DataFrame, spec: Dict[str, Any]) -> tuple[Any, str | None]:
    agg = spec.get("agg")
    if agg == "rows":
        return len(df), None
    if agg == "numeric_cols":
        return int(len(df.select_dtypes(include=[np.number]).columns)), None
    if agg == "completeness":
        if df.empty:
            return 0.0, None
        missing = float(df.isna().mean().mean()) if len(df.columns) else 0.0
        return max(0.0, 1.0 - missing), None

    keywords = spec.get("keywords", [])
    if agg in {"sum", "mean"}:
        col = _find_numeric_column(df, keywords)
        if not col:
            return None, None
        series = pd.to_numeric(df[col], errors="coerce").dropna()
        if series.empty:
            return None, col
        return (series.sum() if agg == "sum" else series.mean()), col

    if agg == "nunique":
        col = _find_any_column(df, keywords)
        if not col:
            return None, None
        return int(df[col].nunique(dropna=True)), col

    return None, None


def compute_pack_kpis(df: pd.DataFrame, pack_id: str) -> List[Dict[str, Any]]:
    if df is None or df.empty:
        return []
    pack = DOMAIN_PACKS.get(pack_id, DOMAIN_PACKS["generic"])
    items: List[Dict[str, Any]] = []
    for spec in pack.get("kpis", []):
        raw, source_col = _compute_metric(df, spec)
        if raw is None:
            continue
        items.append(
            {
                "id": spec.get("id"),
                "label": spec.get("label", spec.get("id", "KPI")),
                "value": _format_value(raw, spec.get("format", "number")),
                "raw": raw,
                "source_column": source_col,
            }
        )
    return items


def generate_pack_alerts(df: pd.DataFrame, pack_id: str) -> List[Dict[str, str]]:
    if df is None or df.empty:
        return [{"severity": "info", "title": "No data", "message": "Load data to activate domain alerts."}]

    alerts: List[Dict[str, str]] = []
    global_missing = float(df.isna().mean().mean()) if len(df.columns) else 0.0
    duplicate_rate = float(df.duplicated().mean()) if len(df) else 0.0

    if global_missing >= 0.12:
        alerts.append(
            {
                "severity": "warning",
                "title": "High missing rate",
                "message": f"Dataset missing values average {global_missing * 100:.1f}%.",
            }
        )
    if duplicate_rate >= 0.05:
        alerts.append(
            {
                "severity": "warning",
                "title": "Duplicate rows detected",
                "message": f"Duplicate rate is {duplicate_rate * 100:.1f}%.",
            }
        )

    if pack_id == "finance":
        margin_col = _find_numeric_column(df, ["margin", "profit_margin", "gross_margin"])
        if margin_col:
            margin_avg = float(pd.to_numeric(df[margin_col], errors="coerce").dropna().mean())
            if margin_avg < 0:
                alerts.append(
                    {
                        "severity": "critical",
                        "title": "Negative average margin",
                        "message": f"Average margin in `{margin_col}` is below zero ({margin_avg:.2f}).",
                    }
                )

    if pack_id == "sales":
        conv_col = _find_numeric_column(df, ["conversion", "win_rate", "close_rate"])
        if conv_col:
            conv_avg = float(pd.to_numeric(df[conv_col], errors="coerce").dropna().mean())
            if conv_avg < 0.1:
                alerts.append(
                    {
                        "severity": "warning",
                        "title": "Low conversion rate",
                        "message": f"Average conversion in `{conv_col}` is {conv_avg * 100:.2f}%.",
                    }
                )

    if not alerts:
        alerts.append({"severity": "success", "title": "Healthy baseline", "message": "No critical domain alerts detected."})

    return alerts[:4]


def apply_domain_pack(base_blueprint: Dict[str, Any] | None, pack_id: str, df: pd.DataFrame | None) -> Dict[str, Any]:
    blueprint = deepcopy(base_blueprint) if isinstance(base_blueprint, dict) else {}
    pack = DOMAIN_PACKS.get(pack_id, DOMAIN_PACKS["generic"])
    blueprint["domain_pack"] = {
        "id": pack_id,
        "title": pack["title"],
        "description": pack["description"],
        "sections": pack.get("sections", []),
        "rules": pack.get("rules", []),
        "kpis": compute_pack_kpis(df, pack_id) if df is not None else [],
        "alerts": generate_pack_alerts(df, pack_id) if df is not None else [],
    }
    return blueprint
