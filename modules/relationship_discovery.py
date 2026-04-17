"""
Auto Relationship Discovery: which category best explains variance in a metric?
Uses simple R² from grouping (variance explained by group means).
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Any


def discover_relationships(
    df: pd.DataFrame,
    metric_cols: List[str] = None,
    category_cols: List[str] = None,
    top_n: int = 5,
) -> List[Dict[str, Any]]:
    """
    For each (category, metric) pair, compute how much variance in metric is explained by category (R² style).
    Returns list of { "category", "metric", "r2", "explained_pct" } sorted by r2 descending.
    """
    if df is None or df.empty:
        return []
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
    if not metric_cols:
        metric_cols = [c for c in num_cols if df[c].nunique() > 1][:10]
    if not category_cols:
        category_cols = [c for c in cat_cols if 2 <= df[c].nunique() <= 50][:10]
    results = []
    for m_col in metric_cols:
        if m_col not in df.columns:
            continue
        y = df[m_col].dropna()
        var_total = y.var()
        if var_total == 0:
            continue
        for c_col in category_cols:
            if c_col not in df.columns:
                continue
            try:
                group_means = df.groupby(c_col)[m_col].mean()
                # R² = 1 - (SS_res / SS_tot); SS_res = sum (y - y_group)^2
                df_sub = df[[c_col, m_col]].dropna()
                if len(df_sub) < 10:
                    continue
                mapped = df_sub[c_col].map(group_means)
                ss_res = ((df_sub[m_col] - mapped) ** 2).sum()
                ss_tot = ((df_sub[m_col] - df_sub[m_col].mean()) ** 2).sum()
                if ss_tot == 0:
                    continue
                r2 = 1 - (ss_res / ss_tot)
                r2 = max(0, min(1, r2))
                results.append({
                    "category": c_col,
                    "metric": m_col,
                    "r2": round(r2, 4),
                    "explained_pct": round(r2 * 100, 1),
                })
            except Exception:
                continue
    results.sort(key=lambda x: x["r2"], reverse=True)
    return results[:top_n]
