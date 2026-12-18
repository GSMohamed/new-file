"""Data quality scoring across 4 dimensions."""
import numpy as np
import pandas as pd


def assess(df: pd.DataFrame) -> dict:
    n = len(df) or 1
    cells = df.size or 1
    completeness = 100 - (df.isna().sum().sum() / cells * 100)
    uniqueness = 100 - (df.duplicated().sum() / n * 100)

    # consistency: share of object columns whose values are already trimmed/cased uniformly
    obj = df.select_dtypes(include=["object"]).columns
    consistent = 0
    for c in obj:
        s = df[c].dropna().astype(str)
        if len(s) and (s == s.str.strip()).mean() > 0.98:
            consistent += 1
    consistency = (consistent / len(obj) * 100) if len(obj) else 100.0

    # validity: numeric columns without extreme outliers (>3 std)
    num = df.select_dtypes(include=[np.number]).columns
    valid = 0
    for c in num:
        s = df[c].dropna()
        if len(s) and s.std():
            valid += (np.abs((s - s.mean()) / s.std()) <= 3).mean()
        else:
            valid += 1
    validity = (valid / len(num) * 100) if len(num) else 100.0

    dims = {"completeness": round(completeness, 1), "uniqueness": round(uniqueness, 1),
            "consistency": round(consistency, 1), "validity": round(validity, 1)}
    dims["overall"] = round(float(np.mean(list(dims.values()))), 1)
    return dims