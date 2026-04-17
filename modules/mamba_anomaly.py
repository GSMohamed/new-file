"""
Mamba Anomaly Detection Engine
Research Source: MambaAD (NeurIPS 2024) + MAAT (Mamba Adaptive Anomaly Transformer)
Simplified State Space Model for anomaly detection on tabular/time series data.
Runs on CPU using NumPy/SciPy (no CUDA required).
"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, List, Any, Tuple
from dataclasses import dataclass, field
from scipy import signal, stats
import warnings
warnings.filterwarnings('ignore')


@dataclass
class AnomalyResult:
    """Anomaly detection result for a column."""
    column: str
    n_anomalies: int
    anomaly_indices: List[int]
    anomaly_scores: np.ndarray
    threshold: float
    method: str
    severity: str  # 'low', 'medium', 'high'
    description: str


@dataclass
class AnomalyReport:
    """Full anomaly detection report."""
    results: List[AnomalyResult]
    total_anomalies: int
    anomaly_rate: float
    summary: str
    heatmap_data: Optional[pd.DataFrame] = None


class MambaSSM:
    """
    Simplified Mamba State Space Model for sequence anomaly detection.
    Core idea from MambaAD: selective state space mechanism with linear complexity.

    Instead of full Mamba (requires CUDA), we implement the key concept:
    - Selective scan: adaptive filtering that learns data distribution
    - State tracking: hidden state captures normal patterns
    - Reconstruction error: anomalies = high reconstruction error
    """

    def __init__(self, state_dim: int = 16, dt_min: float = 0.001, dt_max: float = 0.1):
        self.state_dim = state_dim
        self.dt_min = dt_min
        self.dt_max = dt_max
        self.A = None  # State transition matrix
        self.B = None  # Input matrix
        self.C = None  # Output matrix
        self.fitted = False

    def fit(self, x: np.ndarray):
        """
        Fit the SSM to normal data patterns.
        Learns state matrices A, B, C from the data.
        """
        n = len(x)
        d = self.state_dim

        # Initialize state matrices (HIPPO-inspired initialization)
        # A matrix: captures long-range dependencies
        self.A = -np.eye(d) * 0.5
        for i in range(d - 1):
            self.A[i + 1, i] = 1.0  # Shift register structure

        # B matrix: input projection
        self.B = np.random.randn(d, 1) * 0.1

        # C matrix: output projection (learned from data via pseudoinverse)
        states = self._scan(x)
        if len(states) > 0 and states.shape[0] == len(x):
            try:
                self.C = np.linalg.lstsq(states, x, rcond=None)[0].reshape(1, d)
            except:
                self.C = np.random.randn(1, d) * 0.1
        else:
            self.C = np.random.randn(1, d) * 0.1

        self.fitted = True

    def _scan(self, x: np.ndarray) -> np.ndarray:
        """
        Selective scan operation (core of Mamba).
        Processes the sequence through the SSM with adaptive time steps.
        """
        n = len(x)
        d = self.state_dim
        states = np.zeros((n, d))
        h = np.zeros(d)  # Hidden state

        # Adaptive dt (selective mechanism)
        # Higher dt for unusual values = more sensitivity
        x_std = np.std(x) + 1e-10
        x_normalized = (x - np.mean(x)) / x_std

        for t in range(n):
            # Selective dt: data-dependent discretization
            dt = self.dt_min + (self.dt_max - self.dt_min) * (
                1 / (1 + np.exp(-abs(x_normalized[t])))  # Sigmoid gate
            )

            # Discretize continuous SSM
            A_bar = np.eye(d) + dt * self.A
            B_bar = dt * self.B.flatten()

            # State update: h_t = A_bar * h_{t-1} + B_bar * x_t
            h = A_bar @ h + B_bar * x[t]
            states[t] = h

        return states

    def reconstruct(self, x: np.ndarray) -> np.ndarray:
        """Reconstruct the input sequence using the SSM."""
        if not self.fitted:
            raise ValueError("Model not fitted. Call fit() first.")

        states = self._scan(x)
        reconstructed = states @ self.C.T
        return reconstructed.flatten()

    def anomaly_scores(self, x: np.ndarray) -> np.ndarray:
        """
        Calculate anomaly scores as reconstruction errors.
        Higher score = more anomalous.
        """
        reconstructed = self.reconstruct(x)
        errors = np.abs(x - reconstructed)

        # Normalize to [0, 1]
        max_err = errors.max() + 1e-10
        return errors / max_err


class MambaAnomalyEngine:
    """
    Full anomaly detection engine using Mamba SSM.
    Combines multiple detection methods for robustness.
    """

    def __init__(self):
        self.models: Dict[str, MambaSSM] = {}

    def detect(self, df: pd.DataFrame, sensitivity: float = 0.95,
               max_cols: int = 20) -> AnomalyReport:
        """
        Run anomaly detection on all numeric columns.

        Args:
            df: Input DataFrame
            sensitivity: Anomaly threshold percentile (0.9 = top 10% are anomalies)
            max_cols: Maximum columns to analyze
        """
        num_cols = df.select_dtypes(include=['number']).columns.tolist()[:max_cols]

        if not num_cols:
            return AnomalyReport(
                results=[], total_anomalies=0, anomaly_rate=0,
                summary="⚠️ No numeric columns found."
            )

        results = []
        all_scores = {}

        for col in num_cols:
            data = df[col].dropna().values
            if len(data) < 10:
                continue

            # Run Mamba SSM
            result = self._detect_column(col, data, sensitivity)
            results.append(result)
            all_scores[col] = result.anomaly_scores

        # Build heatmap data
        heatmap_df = None
        if all_scores:
            max_len = max(len(v) for v in all_scores.values())
            heatmap_data = {}
            for col, scores in all_scores.items():
                padded = np.pad(scores, (0, max_len - len(scores)),
                               constant_values=0)
                heatmap_data[col] = padded[:min(200, max_len)]  # Limit for display
            heatmap_df = pd.DataFrame(heatmap_data)

        total = sum(r.n_anomalies for r in results)
        rate = total / (len(df) * len(num_cols)) if num_cols else 0

        summary = self._generate_summary(results, total, rate)

        return AnomalyReport(
            results=results,
            total_anomalies=total,
            anomaly_rate=rate,
            summary=summary,
            heatmap_data=heatmap_df
        )

    def _detect_column(self, col: str, data: np.ndarray,
                        sensitivity: float) -> AnomalyResult:
        """Detect anomalies in a single column using ensemble of methods."""
        # Method 1: Mamba SSM reconstruction
        ssm = MambaSSM(state_dim=min(16, len(data) // 4))
        ssm.fit(data)
        ssm_scores = ssm.anomaly_scores(data)
        self.models[col] = ssm

        # Method 2: Statistical (Z-score)
        z_scores = np.abs(stats.zscore(data, nan_policy='omit'))
        z_normalized = z_scores / (z_scores.max() + 1e-10)

        # Method 3: Local density anomaly (moving window)
        window = max(5, len(data) // 20)
        rolling_mean = pd.Series(data).rolling(window, center=True, min_periods=1).mean().values
        rolling_std = pd.Series(data).rolling(window, center=True, min_periods=1).std().values + 1e-10
        local_scores = np.abs(data - rolling_mean) / rolling_std
        local_normalized = local_scores / (local_scores.max() + 1e-10)

        # Ensemble: weighted average
        ensemble_scores = (
            0.5 * ssm_scores +
            0.25 * z_normalized +
            0.25 * local_normalized
        )

        # Threshold
        threshold = np.percentile(ensemble_scores, sensitivity * 100)
        anomaly_mask = ensemble_scores > threshold
        anomaly_indices = np.where(anomaly_mask)[0].tolist()

        n_anomalies = len(anomaly_indices)
        pct = (n_anomalies / len(data)) * 100

        severity = "low" if pct < 2 else ("medium" if pct < 5 else "high")

        return AnomalyResult(
            column=col,
            n_anomalies=n_anomalies,
            anomaly_indices=anomaly_indices,
            anomaly_scores=ensemble_scores,
            threshold=threshold,
            method="Mamba SSM + Z-Score + Local Density (Ensemble)",
            severity=severity,
            description=(
                f"{col}: {n_anomalies} anomalies ({pct:.1f}%) | "
                f"Severity: {severity.upper()}"
            )
        )

    def _generate_summary(self, results: List[AnomalyResult],
                          total: int, rate: float) -> str:
        """Generate anomaly detection summary."""
        high = [r for r in results if r.severity == 'high']
        medium = [r for r in results if r.severity == 'medium']

        summary = f"🔍 Mamba SSM Anomaly Detection: {total} anomalies across {len(results)} columns\n"
        summary += f"📊 Overall anomaly rate: {rate*100:.2f}%\n"
        if high:
            summary += f"🔴 High severity: {', '.join(r.column for r in high)}\n"
        if medium:
            summary += f"🟡 Medium severity: {', '.join(r.column for r in medium)}"
        return summary


def render_mamba_anomaly_ui(df: pd.DataFrame, lang: str = "ar"):
    """Render Mamba Anomaly Detection UI in Streamlit."""
    import streamlit as st
    import plotly.express as px
    import plotly.graph_objects as go

    st.markdown("""
    <div style="background: linear-gradient(135deg, rgba(239, 68, 68, 0.15) 0%, rgba(220, 38, 38, 0.1) 100%);
                border: 1px solid rgba(239, 68, 68, 0.3); border-radius: 16px; padding: 1.5rem; margin-bottom: 1.5rem;">
        <h3 style="margin:0; background: linear-gradient(135deg, #ef4444, #dc2626);
                   -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
            🐍 Mamba Anomaly Engine — كشف الشذوذ بـ SSM
        </h3>
        <p style="color: #94a3b8; margin: 0.5rem 0 0 0; font-size: 0.9rem;">
            مستوحى من MambaAD (NeurIPS 2024) — State Space Models لكشف الشذوذ بتعقيد خطي
        </p>
    </div>
    """, unsafe_allow_html=True)

    if df is None or df.empty:
        st.warning("⚠️ لا توجد بيانات")
        return

    sensitivity = st.slider(
        "🎚️ حساسية الكشف" if lang == "ar" else "🎚️ Detection Sensitivity",
        0.80, 0.99, 0.95, 0.01,
        key="mamba_sensitivity"
    )

    if st.button("🐍 تشغيل Mamba" if lang == "ar" else "🐍 Run Mamba Detection",
                  use_container_width=True, key="mamba_run"):
        engine = MambaAnomalyEngine()
        with st.spinner("🔬 Mamba SSM scanning..." if lang != "ar" else "🔬 جاري المسح بـ Mamba SSM..."):
            report = engine.detect(df, sensitivity)

        # Summary
        st.info(report.summary)

        # KPI cards
        kpi_cols = st.columns(3)
        with kpi_cols[0]:
            st.metric("Total Anomalies", report.total_anomalies)
        with kpi_cols[1]:
            st.metric("Anomaly Rate", f"{report.anomaly_rate*100:.2f}%")
        with kpi_cols[2]:
            high_count = sum(1 for r in report.results if r.severity == 'high')
            st.metric("High Severity Columns", high_count)

        # Heatmap
        if report.heatmap_data is not None and not report.heatmap_data.empty:
            st.markdown("### 🌡️ Anomaly Heatmap")
            fig = px.imshow(
                report.heatmap_data.T,
                color_continuous_scale='YlOrRd',
                aspect='auto',
                title="Anomaly Scores by Column (rows = observations)"
            )
            fig.update_layout(
                template='plotly_dark',
                paper_bgcolor='rgba(0,0,0,0)',
                font=dict(family="Inter"),
                height=400
            )
            st.plotly_chart(fig, use_container_width=True)

        # Per-column details
        for result in sorted(report.results, key=lambda r: r.n_anomalies, reverse=True):
            severity_colors = {'high': '🔴', 'medium': '🟡', 'low': '🟢'}
            icon = severity_colors.get(result.severity, '⚪')
            with st.expander(f"{icon} {result.column} — {result.n_anomalies} anomalies"):
                st.caption(result.description)
                st.caption(f"Method: {result.method}")

                # Show anomaly scores chart
                fig = go.Figure()
                x = list(range(len(result.anomaly_scores)))
                fig.add_trace(go.Scatter(
                    x=x, y=result.anomaly_scores,
                    mode='lines', name='Anomaly Score',
                    line=dict(color='#3b82f6', width=1)
                ))
                # Threshold line
                fig.add_hline(
                    y=result.threshold,
                    line_dash="dash", line_color="#ef4444",
                    annotation_text=f"Threshold ({result.threshold:.3f})"
                )
                # Highlight anomalies
                if result.anomaly_indices:
                    anom_scores = [result.anomaly_scores[i] for i in result.anomaly_indices
                                   if i < len(result.anomaly_scores)]
                    fig.add_trace(go.Scatter(
                        x=result.anomaly_indices[:len(anom_scores)],
                        y=anom_scores,
                        mode='markers', name='Anomalies',
                        marker=dict(color='#ef4444', size=6)
                    ))

                fig.update_layout(
                    template='plotly_dark',
                    paper_bgcolor='rgba(0,0,0,0)',
                    plot_bgcolor='rgba(0,0,0,0)',
                    height=300,
                    font=dict(family="Inter"),
                    showlegend=True
                )
                st.plotly_chart(fig, use_container_width=True)
