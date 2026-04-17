"""
Proactive warnings before running the pipeline.
Helps users avoid surprises (high missing %, no date column, etc.).
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Any


def get_proactive_warnings(df: pd.DataFrame, lang: str = "en") -> List[Dict[str, Any]]:
    """
    Returns a list of warnings: [ {"id": "...", "message_ar": "...", "message_en": "...", "severity": "info"|"warning" }, ... ]
    """
    if df is None or df.empty:
        return []
    warnings = []
    # 1) High missing in any column (>30%)
    missing_pct = df.isnull().mean() * 100
    for col in missing_pct[missing_pct > 30].index:
        pct = round(missing_pct[col], 1)
        is_date = "date" in str(col).lower() or pd.api.types.is_datetime64_any_dtype(df[col])
        if is_date:
            warnings.append({
                "id": "high_missing_date",
                "message_ar": f"عمود «{col}» به {pct}% قيم ناقصة — قد يؤثر على التحليل الزمني.",
                "message_en": f"Column «{col}» has {pct}% missing — may affect time analysis.",
                "severity": "warning",
            })
        else:
            warnings.append({
                "id": "high_missing",
                "message_ar": f"عمود «{col}» به {pct}% قيم ناقصة.",
                "message_en": f"Column «{col}» has {pct}% missing values.",
                "severity": "warning",
            })
    # 2) No date/datetime column (for trend insights)
    date_cols = df.select_dtypes(include=["datetime64", "datetimetz"]).columns
    date_like = [c for c in df.columns if "date" in str(c).lower() or "time" in str(c).lower()]
    if not len(date_cols) and not date_like:
        warnings.append({
            "id": "no_date_column",
            "message_ar": "لا يوجد عمود تاريخ — تحليل الاتجاهات الزمنية قد لا يظهر.",
            "message_en": "No date column found — time trend analysis may be limited.",
            "severity": "info",
        })
    # 3) Many duplicates
    dup_count = df.duplicated().sum()
    if dup_count > len(df) * 0.1:
        pct = round(dup_count / len(df) * 100, 1)
        warnings.append({
            "id": "many_duplicates",
            "message_ar": f"يوجد {dup_count} صف مكرر ({pct}%) — سيتم معالجته في التنظيف.",
            "message_en": f"{dup_count} duplicate rows ({pct}%) — will be handled in cleaning.",
            "severity": "warning",
        })
    # 4) Very wide (many columns)
    if len(df.columns) > 100:
        warnings.append({
            "id": "many_columns",
            "message_ar": f"عدد الأعمدة كبير ({len(df.columns)}) — قد يستغرق التنظيف وقتاً أطول.",
            "message_en": f"Many columns ({len(df.columns)}) — cleaning may take longer.",
            "severity": "info",
        })
    return warnings
