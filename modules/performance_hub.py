"""
Performance Hub
Dataset sizing, memory estimation, and optimized extract generation for large data.
"""
from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

import numpy as np
import pandas as pd


LARGE_DATASET_ROWS = 200_000
MAX_EXTRACT_ROWS = 120_000


def _safe_to_datetime(series: pd.Series) -> pd.Series:
    """Convert series to datetime while keeping failures as NaT."""
    return pd.to_datetime(series, errors="coerce")


def _infer_date_column(df: pd.DataFrame) -> Optional[str]:
    """Infer the best date/time column for time-based aggregation."""
    if df is None or df.empty:
        return None

    # 1) Native datetime columns first
    dt_cols = df.select_dtypes(include=["datetime", "datetimetz"]).columns.tolist()
    if dt_cols:
        return dt_cols[0]

    # 2) Date-like names with good parse rate
    candidates = [c for c in df.columns if any(k in str(c).lower() for k in ["date", "time", "day", "month", "year"])]
    for col in candidates:
        sample = df[col].dropna().head(300)
        if sample.empty:
            continue
        parsed = _safe_to_datetime(sample)
        parse_rate = float(parsed.notna().mean())
        if parse_rate >= 0.70:
            return col
    return None


def _infer_category_column(df: pd.DataFrame) -> Optional[str]:
    """Infer a useful low-cardinality categorical column."""
    if df is None or df.empty:
        return None
    obj_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
    for col in obj_cols:
        nunique = int(df[col].nunique(dropna=True))
        if 2 <= nunique <= 40:
            return col
    return None


def summarize_dataset(df: Optional[pd.DataFrame]) -> Dict[str, Any]:
    """Build a quick performance summary for a dataframe."""
    if df is None:
        return {
            "rows": 0,
            "columns": 0,
            "numeric_columns": 0,
            "categorical_columns": 0,
            "memory_mb": 0.0,
            "tier": "empty",
            "recommended_extract_rows": 0,
        }

    rows = int(len(df))
    cols = int(len(df.columns))
    numeric_cols = int(len(df.select_dtypes(include=[np.number]).columns))
    categorical_cols = int(len(df.select_dtypes(include=["object", "category"]).columns))
    memory_mb = float(df.memory_usage(deep=True).sum() / (1024 * 1024))

    if rows >= LARGE_DATASET_ROWS:
        tier = "large"
    elif rows >= 50_000:
        tier = "medium"
    elif rows > 0:
        tier = "small"
    else:
        tier = "empty"

    return {
        "rows": rows,
        "columns": cols,
        "numeric_columns": numeric_cols,
        "categorical_columns": categorical_cols,
        "memory_mb": round(memory_mb, 2),
        "tier": tier,
        "recommended_extract_rows": min(rows, MAX_EXTRACT_ROWS),
    }


def _sample_rows(df: pd.DataFrame, max_rows: int) -> pd.DataFrame:
    """Random sample to target size while preserving schema."""
    if len(df) <= max_rows:
        return df.copy()
    return df.sample(max_rows, random_state=42).reset_index(drop=True)


def build_preaggregated_extract(
    df: pd.DataFrame,
    max_rows: int = MAX_EXTRACT_ROWS,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Build a fast dashboard extract:
    - Time + category aggregation when possible.
    - Otherwise smart row sampling.
    """
    if df is None or df.empty:
        return pd.DataFrame(), {"strategy": "empty", "original_rows": 0, "extract_rows": 0}

    original_rows = int(len(df))
    if original_rows <= max_rows:
        return df.copy(), {
            "strategy": "full",
            "original_rows": original_rows,
            "extract_rows": original_rows,
            "reduction_pct": 0.0,
        }

    date_col = _infer_date_column(df)
    category_col = _infer_category_column(df)
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    numeric_cols = [c for c in numeric_cols if df[c].nunique(dropna=True) > 1][:8]

    # Preferred strategy: aggregate by date and optional category
    if date_col and numeric_cols:
        use_cols = [date_col] + numeric_cols + ([category_col] if category_col else [])
        work = df[use_cols].copy()
        work[date_col] = _safe_to_datetime(work[date_col])
        work = work.dropna(subset=[date_col])

        # Day grain keeps predictable size and keeps trend readability.
        work["__grain_date"] = work[date_col].dt.floor("D")
        group_keys = ["__grain_date"] + (["__category"] if category_col else [])
        if category_col:
            work["__category"] = work[category_col].astype(str)

        agg_map = {col: "sum" for col in numeric_cols}
        grouped = work.groupby(group_keys, dropna=False).agg(agg_map).reset_index()
        grouped = grouped.rename(columns={"__grain_date": date_col, "__category": category_col or "category"})
        grouped["record_count"] = work.groupby(group_keys).size().values

        # Keep extract within target size.
        extract = _sample_rows(grouped, max_rows=max_rows)
        reduction = 100.0 * (1 - (len(extract) / max(original_rows, 1)))
        return extract, {
            "strategy": "time_aggregation",
            "date_column": date_col,
            "category_column": category_col,
            "original_rows": original_rows,
            "extract_rows": int(len(extract)),
            "reduction_pct": round(reduction, 2),
        }

    # Fallback strategy: sampling
    sampled = _sample_rows(df, max_rows=max_rows)
    reduction = 100.0 * (1 - (len(sampled) / max(original_rows, 1)))
    return sampled, {
        "strategy": "sampling",
        "date_column": date_col,
        "category_column": category_col,
        "original_rows": original_rows,
        "extract_rows": int(len(sampled)),
        "reduction_pct": round(reduction, 2),
    }
