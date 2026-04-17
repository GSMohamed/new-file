"""
Automated EDA (Exploratory Data Analysis) Module
Generates comprehensive data profiling reports automatically.
Inspired by Sweetviz / ydata-profiling.
"""

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import streamlit as st


@dataclass
class ColumnProfile:
    """Profile for a single column."""
    name: str
    dtype: str
    count: int
    missing: int
    missing_pct: float
    unique: int
    unique_pct: float
    # Numeric
    mean: Optional[float] = None
    median: Optional[float] = None
    std: Optional[float] = None
    min_val: Optional[float] = None
    max_val: Optional[float] = None
    q1: Optional[float] = None
    q3: Optional[float] = None
    skewness: Optional[float] = None
    kurtosis: Optional[float] = None
    zeros: int = 0
    negatives: int = 0
    # Categorical
    top_values: Optional[List[Dict]] = None
    # Quality
    quality_score: float = 0.0
    warnings: List[str] = field(default_factory=list)


@dataclass
class EDAReport:
    """Full EDA report."""
    n_rows: int
    n_cols: int
    memory_mb: float
    duplicate_rows: int
    duplicate_pct: float
    column_profiles: List[ColumnProfile]
    correlations: Optional[pd.DataFrame] = None
    quality_score: float = 0.0
    warnings: List[str] = field(default_factory=list)


class AutoEDAEngine:
    """Automated Exploratory Data Analysis engine."""

    def analyze(self, df: pd.DataFrame) -> EDAReport:
        """Generate full EDA report for a DataFrame."""
        n_rows, n_cols = df.shape
        memory_mb = df.memory_usage(deep=True).sum() / (1024 * 1024)
        dup_rows = int(df.duplicated().sum())

        profiles = []
        for col in df.columns:
            profiles.append(self._profile_column(df, col))

        # Correlation matrix for numeric columns
        num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        corr = df[num_cols].corr() if len(num_cols) >= 2 else None

        # Global quality score
        col_scores = [p.quality_score for p in profiles]
        quality = np.mean(col_scores) if col_scores else 0.0

        # Global warnings
        warnings = []
        if dup_rows > 0:
            warnings.append(f"Found {dup_rows} duplicate rows ({dup_rows/n_rows*100:.1f}%)")
        high_missing = [p.name for p in profiles if p.missing_pct > 30]
        if high_missing:
            warnings.append(f"{len(high_missing)} column(s) have >30% missing values")
        constant_cols = [p.name for p in profiles if p.unique == 1]
        if constant_cols:
            warnings.append(f"{len(constant_cols)} constant column(s) detected")
        if corr is not None:
            high_corr_pairs = []
            for i in range(len(corr.columns)):
                for j in range(i + 1, len(corr.columns)):
                    if abs(corr.iloc[i, j]) > 0.95:
                        high_corr_pairs.append((corr.columns[i], corr.columns[j]))
            if high_corr_pairs:
                warnings.append(f"{len(high_corr_pairs)} highly correlated pairs (|r|>0.95)")

        return EDAReport(
            n_rows=n_rows,
            n_cols=n_cols,
            memory_mb=memory_mb,
            duplicate_rows=dup_rows,
            duplicate_pct=dup_rows / n_rows * 100 if n_rows > 0 else 0,
            column_profiles=profiles,
            correlations=corr,
            quality_score=quality,
            warnings=warnings,
        )

    def _profile_column(self, df: pd.DataFrame, col: str) -> ColumnProfile:
        """Profile a single column."""
        s = df[col]
        count = len(s)
        missing = int(s.isna().sum())
        missing_pct = missing / count * 100 if count > 0 else 0
        unique = int(s.nunique())
        unique_pct = unique / count * 100 if count > 0 else 0

        profile = ColumnProfile(
            name=col,
            dtype=str(s.dtype),
            count=count,
            missing=missing,
            missing_pct=missing_pct,
            unique=unique,
            unique_pct=unique_pct,
        )

        # Quality scoring
        quality = 100.0
        warnings = []

        # Missing data penalty
        if missing_pct > 0:
            quality -= min(missing_pct, 40)
            if missing_pct > 50:
                warnings.append("Majority missing")
            elif missing_pct > 20:
                warnings.append("High missing rate")

        if pd.api.types.is_numeric_dtype(s):
            s_clean = s.dropna()
            if len(s_clean) > 0:
                profile.mean = float(s_clean.mean())
                profile.median = float(s_clean.median())
                profile.std = float(s_clean.std())
                profile.min_val = float(s_clean.min())
                profile.max_val = float(s_clean.max())
                profile.q1 = float(s_clean.quantile(0.25))
                profile.q3 = float(s_clean.quantile(0.75))
                profile.zeros = int((s_clean == 0).sum())
                profile.negatives = int((s_clean < 0).sum())
                try:
                    profile.skewness = float(s_clean.skew())
                    profile.kurtosis = float(s_clean.kurtosis())
                except Exception:
                    pass

                # Quality checks for numeric
                if profile.skewness is not None and abs(profile.skewness) > 3:
                    warnings.append("Highly skewed")
                    quality -= 5
                if unique == 1:
                    warnings.append("Constant column")
                    quality -= 20
                iqr = profile.q3 - profile.q1
                if iqr > 0:
                    outlier_mask = (s_clean < profile.q1 - 1.5 * iqr) | (s_clean > profile.q3 + 1.5 * iqr)
                    outlier_pct = outlier_mask.sum() / len(s_clean) * 100
                    if outlier_pct > 5:
                        warnings.append(f"~{outlier_pct:.0f}% outliers")
                        quality -= min(outlier_pct, 15)
        else:
            # Categorical
            s_clean = s.dropna()
            if len(s_clean) > 0:
                vc = s_clean.value_counts().head(10)
                profile.top_values = [{"value": str(v), "count": int(c), "pct": round(c / len(s_clean) * 100, 1)} for v, c in vc.items()]

                if unique == 1:
                    warnings.append("Constant column")
                    quality -= 20
                elif unique_pct > 95:
                    warnings.append("Near-unique (potential ID)")
                    quality -= 5

        profile.quality_score = max(0, min(100, quality))
        profile.warnings = warnings
        return profile


def render_auto_eda_ui(df: pd.DataFrame, lang: str = "ar"):
    """Render Automated EDA Streamlit UI."""
    st.markdown("""
    <div style="background:linear-gradient(135deg,rgba(16,185,129,0.12),rgba(6,182,212,0.08));
                border:1px solid rgba(16,185,129,0.3); border-radius:16px; padding:1.25rem; margin-bottom:1rem;">
        <h3 style="margin:0; color:#10b981;">📊 Automated EDA Report</h3>
        <p style="margin:0.3rem 0 0; color:#94a3b8; font-size:0.88rem;">
            Comprehensive data profiling — distributions, correlations, quality scores, and warnings.
        </p>
    </div>
    """, unsafe_allow_html=True)

    engine = AutoEDAEngine()

    with st.spinner("Generating EDA report..."):
        report = engine.analyze(df)

    # ── Overview Section ──
    eda_tabs = st.tabs(["📋 Overview", "📈 Distributions", "🔗 Correlations", "❓ Missing Data", "⚠️ Warnings"])

    with eda_tabs[0]:
        _render_overview(report)

    with eda_tabs[1]:
        _render_distributions(df, report)

    with eda_tabs[2]:
        _render_correlations(report)

    with eda_tabs[3]:
        _render_missing(df, report)

    with eda_tabs[4]:
        _render_warnings(report)


def _render_overview(report: EDAReport):
    """Render overview metrics."""
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Rows", f"{report.n_rows:,}")
    c2.metric("Columns", report.n_cols)
    c3.metric("Memory", f"{report.memory_mb:.1f} MB")
    c4.metric("Duplicates", f"{report.duplicate_rows:,}")
    c5.metric("Quality", f"{report.quality_score:.0f}%")

    st.divider()
    st.subheader("Column Profiles")

    # Summary table
    data = []
    for p in report.column_profiles:
        row = {
            "Column": p.name,
            "Type": p.dtype,
            "Missing %": f"{p.missing_pct:.1f}%",
            "Unique": p.unique,
            "Quality": f"{p.quality_score:.0f}%",
            "Warnings": ", ".join(p.warnings) if p.warnings else "✅ OK",
        }
        if p.mean is not None:
            row["Mean"] = f"{p.mean:.2f}"
            row["Std"] = f"{p.std:.2f}" if p.std else "-"
        else:
            row["Mean"] = "-"
            row["Std"] = "-"
        data.append(row)

    st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)


def _render_distributions(df: pd.DataFrame, report: EDAReport):
    """Render distribution charts."""
    num_profiles = [p for p in report.column_profiles if p.mean is not None]
    cat_profiles = [p for p in report.column_profiles if p.top_values is not None]

    if num_profiles:
        st.subheader("Numeric Distributions")
        cols_per_row = 3
        for i in range(0, len(num_profiles), cols_per_row):
            cols = st.columns(cols_per_row)
            for j, p in enumerate(num_profiles[i:i + cols_per_row]):
                with cols[j]:
                    s = df[p.name].dropna()
                    if len(s) > 0:
                        fig = px.histogram(s, nbins=min(50, max(10, int(len(s) ** 0.5))),
                                           title=p.name, template="plotly_dark",
                                           color_discrete_sequence=["#3b82f6"])
                        fig.update_layout(height=250, margin=dict(l=20, r=20, t=40, b=20),
                                          showlegend=False, paper_bgcolor="rgba(0,0,0,0)",
                                          plot_bgcolor="rgba(0,0,0,0)")
                        st.plotly_chart(fig, use_container_width=True)
                        st.caption(f"μ={p.mean:.2f} | σ={p.std:.2f} | skew={p.skewness:.2f}" if p.skewness else "")

    if cat_profiles:
        st.subheader("Categorical Distributions")
        cols_per_row = 3
        for i in range(0, len(cat_profiles), cols_per_row):
            cols = st.columns(cols_per_row)
            for j, p in enumerate(cat_profiles[i:i + cols_per_row]):
                with cols[j]:
                    if p.top_values:
                        tv = pd.DataFrame(p.top_values)
                        fig = px.bar(tv, x="value", y="count", title=p.name,
                                     template="plotly_dark",
                                     color_discrete_sequence=["#8b5cf6"])
                        fig.update_layout(height=250, margin=dict(l=20, r=20, t=40, b=20),
                                          showlegend=False, paper_bgcolor="rgba(0,0,0,0)",
                                          plot_bgcolor="rgba(0,0,0,0)",
                                          xaxis_tickangle=-45)
                        st.plotly_chart(fig, use_container_width=True)


def _render_correlations(report: EDAReport):
    """Render correlation heatmap."""
    if report.correlations is None or report.correlations.empty:
        st.info("Need at least 2 numeric columns for correlation analysis.")
        return

    st.subheader("Correlation Matrix")
    corr = report.correlations

    fig = go.Figure(data=go.Heatmap(
        z=corr.values,
        x=corr.columns.tolist(),
        y=corr.columns.tolist(),
        colorscale="RdBu_r",
        zmid=0,
        text=np.round(corr.values, 2),
        texttemplate="%{text}",
        textfont={"size": 10},
    ))
    fig.update_layout(
        template="plotly_dark",
        height=max(400, len(corr.columns) * 40),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=20, r=20, t=20, b=20),
    )
    st.plotly_chart(fig, use_container_width=True)

    # Top correlations table
    st.subheader("Top Correlations")
    pairs = []
    for i in range(len(corr.columns)):
        for j in range(i + 1, len(corr.columns)):
            pairs.append({
                "Column A": corr.columns[i],
                "Column B": corr.columns[j],
                "Correlation": round(corr.iloc[i, j], 4),
                "Strength": "🔴 Strong" if abs(corr.iloc[i, j]) > 0.7 else
                            "🟡 Moderate" if abs(corr.iloc[i, j]) > 0.4 else "🟢 Weak",
            })
    pairs.sort(key=lambda x: abs(x["Correlation"]), reverse=True)
    st.dataframe(pd.DataFrame(pairs[:20]), use_container_width=True, hide_index=True)


def _render_missing(df: pd.DataFrame, report: EDAReport):
    """Render missing data analysis."""
    missing_data = [(p.name, p.missing, p.missing_pct) for p in report.column_profiles if p.missing > 0]

    if not missing_data:
        st.success("🎉 No missing values found!")
        return

    st.subheader("Missing Values Analysis")

    # Bar chart
    mdf = pd.DataFrame(missing_data, columns=["Column", "Missing Count", "Missing %"])
    mdf = mdf.sort_values("Missing %", ascending=True)

    fig = px.bar(mdf, y="Column", x="Missing %", orientation="h",
                 template="plotly_dark", color="Missing %",
                 color_continuous_scale=["#10b981", "#f59e0b", "#ef4444"])
    fig.update_layout(height=max(300, len(mdf) * 30),
                      paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)",
                      margin=dict(l=20, r=20, t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)

    # Missing pattern matrix (sample)
    st.subheader("Missing Pattern")
    sample_n = min(200, len(df))
    sample = df.sample(n=sample_n, random_state=42) if len(df) > sample_n else df
    missing_cols = [c for c, _, _ in missing_data]
    if missing_cols:
        pattern = sample[missing_cols].isna().astype(int)
        fig = go.Figure(data=go.Heatmap(
            z=pattern.values.T,
            x=list(range(len(pattern))),
            y=missing_cols,
            colorscale=[[0, "#1a2340"], [1, "#ef4444"]],
            showscale=False,
        ))
        fig.update_layout(
            template="plotly_dark",
            height=max(200, len(missing_cols) * 25),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=20, r=20, t=20, b=20),
            xaxis_title="Row (sample)",
        )
        st.plotly_chart(fig, use_container_width=True)
        st.caption("Red = missing value")


def _render_warnings(report: EDAReport):
    """Render warnings and quality issues."""
    st.subheader("Data Quality Warnings")

    if report.warnings:
        for w in report.warnings:
            st.warning(w)
    else:
        st.success("No global warnings.")

    st.divider()
    st.subheader("Per-Column Issues")

    issue_cols = [p for p in report.column_profiles if p.warnings]
    if not issue_cols:
        st.success("All columns look healthy! ✅")
        return

    for p in issue_cols:
        severity = "🔴" if p.quality_score < 50 else "🟡" if p.quality_score < 80 else "🟢"
        with st.expander(f"{severity} {p.name} — Quality: {p.quality_score:.0f}%"):
            for w in p.warnings:
                st.markdown(f"- ⚠️ {w}")
            st.caption(f"Type: {p.dtype} | Missing: {p.missing_pct:.1f}% | Unique: {p.unique}")
