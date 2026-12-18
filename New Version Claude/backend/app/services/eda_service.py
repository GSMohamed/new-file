"""Automated EDA + correlation engine (ports of auto_eda.py & correlation_engine.py)."""
import numpy as np
import pandas as pd


def _profile_column(df: pd.DataFrame, col: str) -> dict:
    s = df[col]
    count = len(s)
    missing = int(s.isna().sum())
    missing_pct = missing / count * 100 if count else 0
    unique = int(s.nunique())
    p = {"name": col, "dtype": str(s.dtype), "missing_pct": round(missing_pct, 1),
         "unique": unique, "warnings": []}
    quality = 100.0
    if missing_pct > 0:
        quality -= min(missing_pct, 40)
        if missing_pct > 50:
            p["warnings"].append("Majority missing")
        elif missing_pct > 20:
            p["warnings"].append("High missing rate")
    if pd.api.types.is_numeric_dtype(s):
        c = s.dropna()
        if len(c):
            p.update(mean=round(float(c.mean()), 2), std=round(float(c.std()), 2),
                     min=float(c.min()), max=float(c.max()))
            try:
                sk = float(c.skew())
                if abs(sk) > 3:
                    p["warnings"].append("Highly skewed"); quality -= 5
            except Exception:
                pass
            q1, q3 = c.quantile(0.25), c.quantile(0.75)
            iqr = q3 - q1
            if iqr > 0:
                out = ((c < q1 - 1.5 * iqr) | (c > q3 + 1.5 * iqr)).sum() / len(c) * 100
                if out > 5:
                    p["warnings"].append(f"~{out:.0f}% outliers"); quality -= min(out, 15)
    else:
        c = s.dropna()
        if len(c):
            vc = c.value_counts().head(8)
            p["top_values"] = [{"value": str(v), "count": int(n),
                                "pct": round(n / len(c) * 100, 1)} for v, n in vc.items()]
    if unique == 1:
        p["warnings"].append("Constant column"); quality -= 20
    p["quality_score"] = max(0, min(100, round(quality)))
    return p


def auto_eda(df: pd.DataFrame) -> dict:
    n_rows, n_cols = df.shape
    dup = int(df.duplicated().sum())
    profiles = [_profile_column(df, c) for c in df.columns]
    num = df.select_dtypes(include=[np.number]).columns.tolist()
    warnings = []
    if dup:
        warnings.append(f"{dup} duplicate rows ({dup/n_rows*100:.1f}%)")
    high_missing = [p["name"] for p in profiles if p["missing_pct"] > 30]
    if high_missing:
        warnings.append(f"{len(high_missing)} column(s) have >30% missing")
    quality = round(float(np.mean([p["quality_score"] for p in profiles]))) if profiles else 0
    return {"n_rows": n_rows, "n_cols": n_cols, "duplicate_rows": dup,
            "quality_score": quality, "warnings": warnings, "columns": profiles,
            "correlation": correlation_summary(df)}


def correlation_summary(df: pd.DataFrame, top_n: int = 8) -> dict:
    num = df.select_dtypes(include=[np.number]).columns
    if len(num) < 2:
        return {"axes": [], "matrix": [], "top": []}
    corr = df[num].corr().round(3)
    mask = np.triu(np.ones_like(corr, dtype=bool), k=1)
    pairs = corr.where(mask).stack().reset_index()
    pairs.columns = ["a", "b", "r"]
    pairs["abs"] = pairs["r"].abs()
    top = pairs.sort_values("abs", ascending=False).head(top_n)
    strength = lambda v: "strong" if abs(v) > 0.7 else ("moderate" if abs(v) > 0.4 else "weak")
    return {
        "axes": list(corr.columns),
        "matrix": corr.values.tolist(),
        "top": [{"a": r.a, "b": r.b, "r": float(r.r),
                 "strength": strength(r.r),
                 "direction": "positive" if r.r > 0 else "negative"} for r in top.itertuples()],
    }