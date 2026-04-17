"""
Synthetic Data Generation Engine
Statistical and ML-based synthetic data generation.
Inspired by SDV / CTGAN / TabDDPM.
"""

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from dataclasses import dataclass, field
from typing import List, Dict, Optional
import streamlit as st

try:
    from sklearn.preprocessing import LabelEncoder, StandardScaler
    from sklearn.decomposition import PCA
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False


@dataclass
class SyntheticDataResult:
    """Result of synthetic data generation."""
    method: str
    n_original: int
    n_synthetic: int
    synthetic_df: pd.DataFrame
    quality_metrics: Dict[str, float]
    column_stats_comparison: Dict[str, Dict]
    time_taken: float


class SyntheticDataEngine:
    """Generates synthetic tabular data."""

    METHODS = {
        "gaussian": "Gaussian Copula (statistical sampling)",
        "bootstrap": "Bootstrap Resampling with noise",
        "kde": "Kernel Density Estimation",
        "permutation": "Column-wise permutation (privacy-safe)",
        "augment": "Statistical Augmentation (jitter + resample)",
    }

    def generate(self, df: pd.DataFrame, method: str = "gaussian",
                 n_samples: int = 1000, noise_level: float = 0.05) -> SyntheticDataResult:
        """Generate synthetic data."""
        import time
        t0 = time.time()

        if method == "gaussian":
            syn_df = self._gaussian_copula(df, n_samples, noise_level)
        elif method == "bootstrap":
            syn_df = self._bootstrap(df, n_samples, noise_level)
        elif method == "kde":
            syn_df = self._kde_sample(df, n_samples)
        elif method == "permutation":
            syn_df = self._permutation(df, n_samples)
        elif method == "augment":
            syn_df = self._augment(df, n_samples, noise_level)
        else:
            syn_df = self._gaussian_copula(df, n_samples, noise_level)

        # Quality metrics
        quality = self._compute_quality(df, syn_df)
        col_comparison = self._column_comparison(df, syn_df)

        return SyntheticDataResult(
            method=method,
            n_original=len(df),
            n_synthetic=len(syn_df),
            synthetic_df=syn_df,
            quality_metrics=quality,
            column_stats_comparison=col_comparison,
            time_taken=time.time() - t0,
        )

    def _gaussian_copula(self, df: pd.DataFrame, n: int, noise: float) -> pd.DataFrame:
        """Gaussian Copula-based generation."""
        result = pd.DataFrame()
        for col in df.columns:
            s = df[col].dropna()
            if pd.api.types.is_numeric_dtype(s):
                mean = s.mean()
                std = s.std()
                if std == 0:
                    std = 1
                # Gaussian sampling + noise
                values = np.random.normal(mean, std * (1 + noise), n)
                # Clip to observed range with some margin
                values = np.clip(values, s.min() - std * 0.5, s.max() + std * 0.5)
                # Match original dtype
                if s.dtype in [np.int64, np.int32]:
                    values = np.round(values).astype(int)
                result[col] = values
            else:
                # Categorical: sample from observed distribution
                probs = s.value_counts(normalize=True)
                result[col] = np.random.choice(probs.index, size=n, p=probs.values)

        return result

    def _bootstrap(self, df: pd.DataFrame, n: int, noise: float) -> pd.DataFrame:
        """Bootstrap resampling with additive noise."""
        # Sample with replacement
        indices = np.random.choice(len(df), size=n, replace=True)
        syn = df.iloc[indices].reset_index(drop=True).copy()

        # Add noise to numeric columns
        for col in syn.select_dtypes(include=[np.number]).columns:
            std = df[col].std()
            if std > 0:
                syn[col] = syn[col] + np.random.normal(0, std * noise, n)

        return syn

    def _kde_sample(self, df: pd.DataFrame, n: int) -> pd.DataFrame:
        """KDE-based sampling for numeric, frequency for categorical."""
        result = pd.DataFrame()

        for col in df.columns:
            s = df[col].dropna()
            if pd.api.types.is_numeric_dtype(s) and len(s) > 1:
                try:
                    from scipy.stats import gaussian_kde
                    kde = gaussian_kde(s.values, bw_method="scott")
                    samples = kde.resample(n).flatten()
                    if s.dtype in [np.int64, np.int32]:
                        samples = np.round(samples).astype(int)
                    result[col] = samples
                except Exception:
                    result[col] = np.random.choice(s.values, size=n, replace=True)
            else:
                probs = s.value_counts(normalize=True)
                result[col] = np.random.choice(probs.index, size=n, p=probs.values) if len(probs) > 0 else [None] * n

        return result

    def _permutation(self, df: pd.DataFrame, n: int) -> pd.DataFrame:
        """Column-wise permutation (privacy-preserving)."""
        syn = pd.DataFrame()
        for col in df.columns:
            values = df[col].dropna().values
            if len(values) > 0:
                syn[col] = np.random.choice(values, size=n, replace=True)
            else:
                syn[col] = [None] * n
        return syn

    def _augment(self, df: pd.DataFrame, n: int, noise: float) -> pd.DataFrame:
        """Statistical augmentation: resample + jitter."""
        # Start with bootstrap
        syn = self._bootstrap(df, n, noise)

        # Additional augmentation: swap some values
        for col in syn.select_dtypes(include=[np.number]).columns:
            mask = np.random.random(n) < 0.1  # 10% of values
            syn.loc[mask, col] = df[col].sample(n=int(mask.sum()), replace=True).values

        return syn

    def _compute_quality(self, original: pd.DataFrame, synthetic: pd.DataFrame) -> Dict[str, float]:
        """Compute overall quality metrics."""
        quality = {}
        num_cols = original.select_dtypes(include=[np.number]).columns.tolist()
        num_cols = [c for c in num_cols if c in synthetic.columns]

        if num_cols:
            # Statistical similarity (mean absolute difference of means, normalized)
            mean_diffs = []
            std_diffs = []
            for col in num_cols:
                orig_std = original[col].std()
                if orig_std > 0:
                    mean_diffs.append(abs(original[col].mean() - synthetic[col].mean()) / orig_std)
                    std_diffs.append(abs(original[col].std() - synthetic[col].std()) / orig_std)

            quality["mean_similarity"] = round(max(0, 100 - np.mean(mean_diffs) * 100), 1) if mean_diffs else 100
            quality["std_similarity"] = round(max(0, 100 - np.mean(std_diffs) * 100), 1) if std_diffs else 100

            # Correlation preservation
            if len(num_cols) >= 2:
                orig_corr = original[num_cols].corr().values.flatten()
                syn_corr = synthetic[num_cols].corr().values.flatten()
                mask = ~(np.isnan(orig_corr) | np.isnan(syn_corr))
                if mask.any():
                    corr_diff = np.abs(orig_corr[mask] - syn_corr[mask]).mean()
                    quality["correlation_preservation"] = round(max(0, 100 - corr_diff * 100), 1)

        # Categorical distribution similarity
        cat_cols = original.select_dtypes(include=["object", "category"]).columns.tolist()
        cat_cols = [c for c in cat_cols if c in synthetic.columns]
        if cat_cols:
            dist_scores = []
            for col in cat_cols:
                orig_dist = original[col].value_counts(normalize=True)
                syn_dist = synthetic[col].value_counts(normalize=True)
                common = set(orig_dist.index) & set(syn_dist.index)
                if common:
                    diff = sum(abs(orig_dist.get(v, 0) - syn_dist.get(v, 0)) for v in orig_dist.index) / 2
                    dist_scores.append(max(0, 100 - diff * 100))
            quality["categorical_similarity"] = round(np.mean(dist_scores), 1) if dist_scores else 100

        # Overall
        quality["overall"] = round(np.mean(list(quality.values())), 1) if quality else 0
        return quality

    def _column_comparison(self, original: pd.DataFrame, synthetic: pd.DataFrame) -> Dict[str, Dict]:
        """Compare per-column statistics."""
        comparison = {}
        for col in original.columns:
            if col not in synthetic.columns:
                continue

            comp = {"column": col}
            if pd.api.types.is_numeric_dtype(original[col]):
                comp["orig_mean"] = round(float(original[col].mean()), 4)
                comp["syn_mean"] = round(float(synthetic[col].mean()), 4)
                comp["orig_std"] = round(float(original[col].std()), 4)
                comp["syn_std"] = round(float(synthetic[col].std()), 4)
                comp["orig_min"] = round(float(original[col].min()), 4)
                comp["syn_min"] = round(float(synthetic[col].min()), 4)
                comp["orig_max"] = round(float(original[col].max()), 4)
                comp["syn_max"] = round(float(synthetic[col].max()), 4)
            else:
                comp["orig_unique"] = int(original[col].nunique())
                comp["syn_unique"] = int(synthetic[col].nunique())
                comp["orig_top"] = str(original[col].mode()[0]) if len(original[col].mode()) > 0 else "-"
                comp["syn_top"] = str(synthetic[col].mode()[0]) if len(synthetic[col].mode()) > 0 else "-"

            comparison[col] = comp
        return comparison


def render_synthetic_data_ui(df: pd.DataFrame, lang: str = "ar"):
    """Render Synthetic Data Generation UI."""
    st.markdown("""
    <div style="background:linear-gradient(135deg,rgba(6,182,212,0.12),rgba(16,185,129,0.08));
                border:1px solid rgba(6,182,212,0.3); border-radius:16px; padding:1.25rem; margin-bottom:1rem;">
        <h3 style="margin:0; color:#06b6d4;">🧪 Synthetic Data Generator</h3>
        <p style="margin:0.3rem 0 0; color:#94a3b8; font-size:0.88rem;">
            Generate realistic synthetic data for training, testing, and privacy preservation.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Settings
    col1, col2, col3 = st.columns(3)
    with col1:
        method = st.selectbox("Generation Method",
                               list(SyntheticDataEngine.METHODS.keys()),
                               format_func=lambda x: f"{x} — {SyntheticDataEngine.METHODS[x]}",
                               key="sd_method")
    with col2:
        n_samples = st.number_input("Number of Samples", 100, 100000, min(1000, len(df) * 2),
                                     step=100, key="sd_nsamples")
    with col3:
        noise = st.slider("Noise Level", 0.0, 0.5, 0.05, 0.01, key="sd_noise")

    if st.button("🧪 Generate Synthetic Data", key="sd_run", use_container_width=True):
        engine = SyntheticDataEngine()
        with st.spinner(f"Generating {n_samples:,} synthetic rows..."):
            try:
                result = engine.generate(df, method=method, n_samples=n_samples, noise_level=noise)
                st.session_state["sd_result"] = result
            except Exception as e:
                st.error(f"Error: {e}")
                return

    result = st.session_state.get("sd_result")
    if result is None:
        st.info("Configure settings and click Generate.")
        return

    # Results
    res_tabs = st.tabs(["📊 Quality Report", "📈 Distribution Comparison", "📋 Data Preview"])

    with res_tabs[0]:
        _render_quality_report(result)

    with res_tabs[1]:
        _render_distribution_comparison(df, result)

    with res_tabs[2]:
        _render_data_preview(result)


def _render_quality_report(result: SyntheticDataResult):
    """Render quality metrics."""
    st.subheader("Generation Quality")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Method", result.method)
    c2.metric("Synthetic Rows", f"{result.n_synthetic:,}")
    c3.metric("Overall Quality", f"{result.quality_metrics.get('overall', 0):.0f}%")
    c4.metric("Time", f"{result.time_taken:.2f}s")

    # Quality breakdown
    st.subheader("Quality Breakdown")
    q_items = [(k, v) for k, v in result.quality_metrics.items() if k != "overall"]
    if q_items:
        cols = st.columns(len(q_items))
        for i, (k, v) in enumerate(q_items):
            color = "#10b981" if v >= 80 else "#f59e0b" if v >= 60 else "#ef4444"
            cols[i].markdown(f"""
            <div style="text-align:center; padding:0.75rem; background:rgba(21,29,50,0.65);
                        border:1px solid {color}44; border-radius:12px;">
                <div style="font-size:1.5rem; font-weight:700; color:{color};">{v:.0f}%</div>
                <div style="font-size:0.75rem; color:#94a3b8; margin-top:0.25rem;">
                    {k.replace('_', ' ').title()}
                </div>
            </div>
            """, unsafe_allow_html=True)

    # Column comparison table
    st.subheader("Column Statistics Comparison")
    data = []
    for col, comp in result.column_stats_comparison.items():
        if "orig_mean" in comp:
            data.append({
                "Column": col,
                "Orig Mean": comp["orig_mean"],
                "Syn Mean": comp["syn_mean"],
                "Orig Std": comp["orig_std"],
                "Syn Std": comp["syn_std"],
            })
        else:
            data.append({
                "Column": col,
                "Orig Mean": f"unique:{comp.get('orig_unique', '-')}",
                "Syn Mean": f"unique:{comp.get('syn_unique', '-')}",
                "Orig Std": f"top:{comp.get('orig_top', '-')}",
                "Syn Std": f"top:{comp.get('syn_top', '-')}",
            })
    if data:
        st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)


def _render_distribution_comparison(original: pd.DataFrame, result: SyntheticDataResult):
    """Render side-by-side distribution plots."""
    st.subheader("Distribution Comparison: Original vs Synthetic")

    num_cols = original.select_dtypes(include=[np.number]).columns.tolist()
    num_cols = [c for c in num_cols if c in result.synthetic_df.columns][:6]

    for col in num_cols:
        fig = go.Figure()
        fig.add_trace(go.Histogram(x=original[col].dropna(), name="Original",
                                    marker_color="#3b82f6", opacity=0.6,
                                    nbinsx=30))
        fig.add_trace(go.Histogram(x=result.synthetic_df[col].dropna(), name="Synthetic",
                                    marker_color="#ec4899", opacity=0.6,
                                    nbinsx=30))
        fig.update_layout(
            title=col, barmode="overlay", template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            height=300, margin=dict(l=20, r=20, t=40, b=20),
        )
        st.plotly_chart(fig, use_container_width=True)


def _render_data_preview(result: SyntheticDataResult):
    """Render data preview and download."""
    st.subheader(f"Synthetic Data ({result.n_synthetic:,} rows)")
    st.dataframe(result.synthetic_df.head(100), use_container_width=True, hide_index=True)

    col_a, col_b = st.columns(2)
    with col_a:
        csv = result.synthetic_df.to_csv(index=False)
        st.download_button("📥 Download Synthetic CSV", csv, "synthetic_data.csv",
                           "text/csv", key="sd_download", use_container_width=True)
    with col_b:
        if st.button("💾 Save to Session (append)", key="sd_save", use_container_width=True):
            existing = st.session_state.get("cleaned_data")
            if existing is not None and not existing.empty:
                combined = pd.concat([existing, result.synthetic_df], ignore_index=True)
                st.session_state["cleaned_data"] = combined
                st.success(f"Appended! Total rows: {len(combined):,}")
            else:
                st.session_state["cleaned_data"] = result.synthetic_df
                st.success(f"Saved {result.n_synthetic:,} synthetic rows.")
