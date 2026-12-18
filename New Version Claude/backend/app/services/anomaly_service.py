"""Multi-algorithm anomaly detection ensemble (port of advanced_anomaly.py)."""
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import StandardScaler


def _run(X_scaled, X_raw, method, contamination):
    n = len(X_scaled)
    if method == "isolation_forest":
        m = IsolationForest(contamination=contamination, random_state=42, n_estimators=100)
        preds = m.fit_predict(X_scaled)
        scores = -m.decision_function(X_scaled)
        scores = (scores - scores.min()) / (scores.max() - scores.min() + 1e-10)
        return preds == -1, scores
    if method == "lof":
        k = min(20, max(5, n // 10))
        m = LocalOutlierFactor(n_neighbors=k, contamination=contamination)
        preds = m.fit_predict(X_scaled)
        scores = -m.negative_outlier_factor_
        scores = (scores - scores.min()) / (scores.max() - scores.min() + 1e-10)
        return preds == -1, scores
    if method == "zscore":
        z = np.abs(X_scaled).max(axis=1)
        thr = np.percentile(z, (1 - contamination) * 100)
        return z > thr, (z - z.min()) / (z.max() - z.min() + 1e-10)
    if method == "iqr":
        q1, q3 = np.percentile(X_raw, 25, axis=0), np.percentile(X_raw, 75, axis=0)
        iqr = q3 - q1
        dims = ((X_raw < q1 - 1.5 * iqr) | (X_raw > q3 + 1.5 * iqr)).sum(axis=1)
        return dims > 0, dims / X_raw.shape[1]
    raise ValueError(f"Unknown method: {method}")


def detect(df: pd.DataFrame, methods=None, contamination=0.05, min_agreement=2) -> dict:
    num = df.select_dtypes(include=[np.number]).columns.tolist()
    if not num:
        raise ValueError("No numeric columns for anomaly detection.")
    methods = methods or ["isolation_forest", "lof", "zscore", "iqr"]
    X = df[num].fillna(df[num].median())
    X_scaled = StandardScaler().fit_transform(X)

    per_method, agreement, score_sum = [], np.zeros(len(X)), np.zeros(len(X))
    for method in methods:
        try:
            mask, scores = _run(X_scaled, X.values, method, contamination)
        except Exception:
            continue
        agreement += mask.astype(int)
        score_sum += scores
        per_method.append({"method": method, "anomalies": int(mask.sum()),
                           "rate": round(mask.sum() / len(X) * 100, 1)})

    consensus = agreement >= min(min_agreement, len(per_method) or 1)
    scores = score_sum / max(len(per_method), 1)

    # feature importance: standardized mean shift between normal & anomalous
    importance = {}
    if consensus.sum():
        normal, anom = X[~consensus], X[consensus]
        for c in num:
            std = normal[c].std()
            importance[c] = round(abs(anom[c].mean() - normal[c].mean()) / std, 3) if std else 0.0
        mx = max(importance.values()) or 1
        importance = {k: round(v / mx * 100, 1) for k, v in sorted(importance.items(), key=lambda x: -x[1])}

    idx = np.where(consensus)[0][:200]
    rows = df.iloc[idx].copy()
    rows.insert(0, "anomaly_score", np.round(scores[idx], 3))
    return {
        "total": len(X), "anomalies": int(consensus.sum()),
        "rate": round(consensus.sum() / len(X) * 100, 1),
        "methods": per_method, "feature_importance": importance,
        "rows": rows.fillna("").astype(str).to_dict(orient="records"),
    }