"""
Chart Advisor: suggest best chart type for selected columns.
"""
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional


def suggest_chart_type(
    x_col: str,
    y_col: Optional[str],
    df: pd.DataFrame,
    lang: str = "en",
) -> Dict[str, Any]:
    """
    Suggests chart type and short reason.
    Returns: { "recommended_type": "bar"|"line"|"scatter"|"pie"|"box", "reason_ar", "reason_en" }
    """
    if df is None or x_col not in df.columns:
        return {"recommended_type": "bar", "reason_ar": "افتراضي", "reason_en": "Default"}
    x_series = df[x_col].dropna()
    x_nunique = x_series.nunique()
    x_is_numeric = pd.api.types.is_numeric_dtype(df[x_col])
    y_nunique = None
    y_is_numeric = False
    if y_col and y_col in df.columns:
        y_series = df[y_col].dropna()
        y_nunique = y_series.nunique()
        y_is_numeric = pd.api.types.is_numeric_dtype(df[y_col])
    # Rules
    if y_col is None or not y_col:
        if x_nunique <= 8 and not x_is_numeric:
            return {"recommended_type": "pie", "reason_ar": "فئات قليلة مناسبة للدائري.", "reason_en": "Few categories suit pie chart."}
        if x_is_numeric:
            return {"recommended_type": "histogram", "reason_ar": "توزيع عمود رقمي واحد.", "reason_en": "Distribution of single numeric column."}
        return {"recommended_type": "bar", "reason_ar": "عرض التكرار حسب الفئة.", "reason_en": "Frequency by category."}
    if x_is_numeric and y_is_numeric:
        if x_nunique > 15 or y_nunique > 15:
            return {"recommended_type": "scatter", "reason_ar": "عمودان رقميان — مبعثر يوضح العلاقة.", "reason_en": "Two numerics — scatter shows relationship."}
        return {"recommended_type": "line", "reason_ar": "قيم رقمية — خط يوضح الاتجاه.", "reason_en": "Numeric values — line shows trend."}
    if not x_is_numeric and y_is_numeric:
        if x_nunique > 12:
            return {"recommended_type": "bar", "reason_ar": "فئات كثيرة — أشرطة أسهل قراءة.", "reason_en": "Many categories — bars easier to read."}
        return {"recommended_type": "bar", "reason_ar": "فئة مقابل مقياس — أشرطة مناسبة.", "reason_en": "Category vs metric — bars suitable."}
    return {"recommended_type": "bar", "reason_ar": "افتراضي", "reason_en": "Default"}
