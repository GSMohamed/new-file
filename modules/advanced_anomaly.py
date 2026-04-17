"""
Advanced Anomaly Detection Module
Multi-algorithm ensemble: IsolationForest, LOF, DBSCAN, Z-Score, IQR.
Inspired by PyOD / Anomalib.
"""

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
import streamlit as st

try:
    from sklearn.ensemble import IsolationForest
    from sklearn.neighbors import LocalOutlierFactor
    from sklearn.cluster import DBSCAN
    from sklearn.preprocessing import StandardScaler
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False


@dataclass
class AnomalyDetectionResult:
    """Result from a single anomaly detection method."""
    method: str
    anomaly_mask: np.ndarray
    scores: np.ndarray
    n_anomalies: int
    anomaly_pct: float
    params: Dict[str, any] = field(default_factory=dict)


@dataclass
class EnsembleResult:
    """Combined results from multiple methods."""
    individual_results: List[AnomalyDetectionResult]
    consensus_mask: np.ndarray
    consensus_scores: np.ndarray
    n_consensus_anomalies: int
    feature_importance: Dict[str, float]


class AdvancedAnomalyEngine:
    """Multi-algorithm anomaly detection engine."""

    def detect(self, df: pd.DataFrame, methods: List[str] = None,
               contamination: float = 0.05, min_agreement: int = 2) -> EnsembleResult:
        """Run multiple anomaly detection methods and return ensemble results."""
        num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if not num_cols:
            raise ValueError("No numeric columns found for anomaly detection.")

        X = df[num_cols].copy()
        X = X.fillna(X.median())
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)

        if methods is None:
            methods = ["isolation_forest", "lof", "zscore", "iqr"]

        results = []
        for method in methods:
            try:
                res = self._run_method(X_scaled, X.values, method, contamination)
                results.append(res)
            except Exception as e:
                st.warning(f"Method {method} failed: {e}")

        if not results:
            raise ValueError("All methods failed.")

        # Consensus: a point is anomaly if >= min_agreement methods agree
        agreement_count = np.zeros(len(X))
        score_sum = np.zeros(len(X))
        for r in results:
            agreement_count += r.anomaly_mask.astype(int)
            score_sum += r.scores

        consensus_mask = agreement_count >= min(min_agreement, len(results))
        consensus_scores = score_sum / len(results)

        # Feature importance for anomalies
        feature_importance = self._compute_feature_importance(X, consensus_mask, num_cols)

        return EnsembleResult(
            individual_results=results,
            consensus_mask=consensus_mask,
            consensus_scores=consensus_scores,
            n_consensus_anomalies=int(consensus_mask.sum()),
            feature_importance=feature_importance,
        )

    def _run_method(self, X_scaled: np.ndarray, X_raw: np.ndarray,
                    method: str, contamination: float) -> AnomalyDetectionResult:
        """Run a single detection method."""
        n = len(X_scaled)

        if method == "isolation_forest" and HAS_SKLEARN:
            model = IsolationForest(contamination=contamination, random_state=42, n_estimators=100)
            preds = model.fit_predict(X_scaled)
            scores = -model.decision_function(X_scaled)
            scores = (scores - scores.min()) / (scores.max() - scores.min() + 1e-10)
            mask = preds == -1

        elif method == "lof" and HAS_SKLEARN:
            n_neighbors = min(20, max(5, n // 10))
            model = LocalOutlierFactor(n_neighbors=n_neighbors, contamination=contamination)
            preds = model.fit_predict(X_scaled)
            scores = -model.negative_outlier_factor_
            scores = (scores - scores.min()) / (scores.max() - scores.min() + 1e-10)
            mask = preds == -1

        elif method == "dbscan" and HAS_SKLEARN:
            eps = np.percentile(np.std(X_scaled, axis=0), 50) * 1.5
            model = DBSCAN(eps=max(0.5, eps), min_samples=max(3, n // 50))
            labels = model.fit_predict(X_scaled)
            mask = labels == -1
            scores = mask.astype(float)

        elif method == "zscore":
            z_scores = np.abs(X_scaled)
            max_z = z_scores.max(axis=1)
            threshold = np.percentile(max_z, (1 - contamination) * 100)
            mask = max_z > threshold
            scores = (max_z - max_z.min()) / (max_z.max() - max_z.min() + 1e-10)

        elif method == "iqr":
            q1 = np.percentile(X_raw, 25, axis=0)
            q3 = np.percentile(X_raw, 75, axis=0)
            iqr = q3 - q1
            lower = q1 - 1.5 * iqr
            upper = q3 + 1.5 * iqr
            outlier_dims = ((X_raw < lower) | (X_raw > upper)).sum(axis=1)
            mask = outlier_dims > 0
            scores = outlier_dims / X_raw.shape[1]

        else:
            raise ValueError(f"Unknown or unavailable method: {method}")

        return AnomalyDetectionResult(
            method=method,
            anomaly_mask=mask,
            scores=scores,
            n_anomalies=int(mask.sum()),
            anomaly_pct=mask.sum() / n * 100,
            params={"contamination": contamination},
        )

    def _compute_feature_importance(self, X: pd.DataFrame, anomaly_mask: np.ndarray,
                                     columns: List[str]) -> Dict[str, float]:
        """Compute which features contribute most to anomalies."""
        if anomaly_mask.sum() == 0:
            return {c: 0.0 for c in columns}

        normal = X[~anomaly_mask]
        anomalous = X[anomaly_mask]

        importance = {}
        for i, col in enumerate(columns):
            if len(normal) > 0 and len(anomalous) > 0:
                normal_mean = normal.iloc[:, i].mean() if isinstance(normal, pd.DataFrame) else normal[:, i].mean()
                normal_std = normal.iloc[:, i].std() if isinstance(normal, pd.DataFrame) else normal[:, i].std()
                anom_mean = anomalous.iloc[:, i].mean() if isinstance(anomalous, pd.DataFrame) else anomalous[:, i].mean()
                if normal_std > 0:
                    importance[col] = abs(anom_mean - normal_mean) / normal_std
                else:
                    importance[col] = 0.0
            else:
                importance[col] = 0.0

        # Normalize
        max_imp = max(importance.values()) if importance.values() else 1
        if max_imp > 0:
            importance = {k: round(v / max_imp * 100, 1) for k, v in importance.items()}

        return dict(sorted(importance.items(), key=lambda x: x[1], reverse=True))


def render_advanced_anomaly_ui(df: pd.DataFrame, lang: str = "ar"):
    """Render Advanced Anomaly Detection UI."""
    st.markdown("""
    <div style="background:linear-gradient(135deg,rgba(239,68,68,0.12),rgba(245,158,11,0.08));
                border:1px solid rgba(239,68,68,0.3); border-radius:16px; padding:1.25rem; margin-bottom:1rem;">
        <h3 style="margin:0; color:#ef4444;">🔍 Advanced Anomaly Detection</h3>
        <p style="margin:0.3rem 0 0; color:#94a3b8; font-size:0.88rem;">
            Multi-algorithm ensemble — IsolationForest, LOF, DBSCAN, Z-Score, IQR
        </p>
    </div>
    """, unsafe_allow_html=True)

    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if not num_cols:
        st.warning("No numeric columns found for anomaly detection.")
        return

    # Settings
    col_s1, col_s2, col_s3 = st.columns(3)
    with col_s1:
        contamination = st.slider("Expected Anomaly Rate", 0.01, 0.20, 0.05, 0.01,
                                  key="aad_contamination")
    with col_s2:
        available_methods = ["isolation_forest", "lof", "zscore", "iqr"]
        if HAS_SKLEARN:
            available_methods.append("dbscan")
        methods = st.multiselect("Methods", available_methods,
                                 default=["isolation_forest", "zscore", "iqr"],
                                 key="aad_methods")
    with col_s3:
        min_agreement = st.slider("Min Method Agreement", 1, max(1, len(methods)), min(2, len(methods)),
                                  key="aad_agreement")

    if not methods:
        st.warning("Select at least one method.")
        return

    if st.button("🔎 Run Anomaly Detection", key="aad_run", use_container_width=True):
        engine = AdvancedAnomalyEngine()
        with st.spinner("Detecting anomalies..."):
            try:
                result = engine.detect(df, methods=methods,
                                       contamination=contamination,
                                       min_agreement=min_agreement)
                st.session_state["aad_result"] = result
            except Exception as e:
                st.error(f"Error: {e}")
                return

    result = st.session_state.get("aad_result")
    if result is None:
        st.info("Configure settings and click Run.")
        return

    # Results tabs
    res_tabs = st.tabs(["📊 Summary", "🔬 Method Comparison", "🎯 Feature Importance", "📋 Anomaly Data"])

    with res_tabs[0]:
        _render_anomaly_summary(result, df, num_cols)

    with res_tabs[1]:
        _render_method_comparison(result)

    with res_tabs[2]:
        _render_feature_importance(result)

    with res_tabs[3]:
        _render_anomaly_data(result, df)


def _render_anomaly_summary(result: EnsembleResult, df: pd.DataFrame, num_cols: List[str]):
    """Render anomaly summary."""
    n = len(result.consensus_mask)
    n_anom = result.n_consensus_anomalies

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Points", f"{n:,}")
    c2.metric("Anomalies Found", f"{n_anom:,}")
    c3.metric("Anomaly Rate", f"{n_anom / n * 100:.1f}%")

    # Scatter plot of top 2 features
    if len(num_cols) >= 2:
        st.subheader("Anomaly Scatter (Top 2 Features)")
        sorted_features = sorted(result.feature_importance.items(), key=lambda x: x[1], reverse=True)
        feat1 = sorted_features[0][0] if sorted_features else num_cols[0]
        feat2 = sorted_features[1][0] if len(sorted_features) > 1 else num_cols[1]

        plot_df = df[[feat1, feat2]].copy()
        plot_df["Anomaly"] = np.where(result.consensus_mask, "Anomaly", "Normal")
        plot_df["Score"] = result.consensus_scores

        fig = px.scatter(plot_df, x=feat1, y=feat2, color="Anomaly",
                         color_discrete_map={"Normal": "#3b82f6", "Anomaly": "#ef4444"},
                         size="Score", template="plotly_dark", opacity=0.7)
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          height=450, margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig, use_container_width=True)


def _render_method_comparison(result: EnsembleResult):
    """Render method comparison."""
    st.subheader("Method Comparison")
    data = []
    for r in result.individual_results:
        data.append({
            "Method": r.method.replace("_", " ").title(),
            "Anomalies": r.n_anomalies,
            "Rate": f"{r.anomaly_pct:.1f}%",
        })
    st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)

    # Agreement chart
    st.subheader("Method Agreement Distribution")
    agreement = np.zeros(len(result.consensus_mask))
    for r in result.individual_results:
        agreement += r.anomaly_mask.astype(int)

    fig = px.histogram(x=agreement, nbins=len(result.individual_results) + 1,
                       template="plotly_dark",
                       labels={"x": "Number of Methods Flagging as Anomaly"},
                       color_discrete_sequence=["#8b5cf6"])
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      height=300, margin=dict(l=20, r=20, t=20, b=20), showlegend=False)
    st.plotly_chart(fig, use_container_width=True)


def _render_feature_importance(result: EnsembleResult):
    """Render feature importance for anomalies."""
    st.subheader("Feature Importance for Anomalies")
    if not result.feature_importance:
        st.info("No feature importance data.")
        return

    fi_df = pd.DataFrame([
        {"Feature": k, "Importance": v} for k, v in result.feature_importance.items()
    ]).sort_values("Importance", ascending=True)

    fig = px.bar(fi_df, y="Feature", x="Importance", orientation="h",
                 template="plotly_dark", color="Importance",
                 color_continuous_scale=["#1a2340", "#ef4444"])
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      height=max(300, len(fi_df) * 30), margin=dict(l=20, r=20, t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)


def _render_anomaly_data(result: EnsembleResult, df: pd.DataFrame):
    """Render anomalous rows."""
    anomaly_df = df[result.consensus_mask].copy()
    st.subheader(f"Anomalous Rows ({len(anomaly_df):,})")

    if anomaly_df.empty:
        st.success("No anomalies detected with current settings.")
        return

    anomaly_df.insert(0, "Anomaly_Score", result.consensus_scores[result.consensus_mask])
    anomaly_df = anomaly_df.sort_values("Anomaly_Score", ascending=False)
    st.dataframe(anomaly_df.head(200), use_container_width=True, hide_index=True)

    csv = anomaly_df.to_csv(index=False)
    st.download_button("📥 Download Anomalies CSV", csv, "anomalies.csv", "text/csv",
                       key="aad_download")
