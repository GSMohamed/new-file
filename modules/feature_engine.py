"""
Automated Feature Engineering Module
Auto-generates derived features: interactions, ratios, transforms, binning, date decomposition.
Inspired by OpenFE / AutoFeat.
"""

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
import streamlit as st

try:
    from sklearn.feature_selection import mutual_info_regression, mutual_info_classif
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False


@dataclass
class GeneratedFeature:
    """A single generated feature."""
    name: str
    description: str
    source_columns: List[str]
    transform_type: str  # interaction, ratio, log, sqrt, bin, date_decomp, polynomial, one_hot
    importance: float = 0.0  # 0-100


@dataclass
class FeatureEngineeringResult:
    """Result of feature engineering."""
    original_columns: int
    generated_features: List[GeneratedFeature]
    enhanced_df: pd.DataFrame
    total_features: int


class FeatureEngineer:
    """Automated feature engineering engine."""

    def generate_features(self, df: pd.DataFrame,
                          interactions: bool = True,
                          ratios: bool = True,
                          transforms: bool = True,
                          binning: bool = True,
                          date_decompose: bool = True,
                          max_features: int = 50) -> FeatureEngineeringResult:
        """Auto-generate derived features."""
        enhanced = df.copy()
        generated = []

        num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
        date_cols = [c for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c])]

        # Detect date-like strings
        for c in cat_cols[:]:
            try:
                pd.to_datetime(df[c].dropna().head(20), errors="raise")
                date_cols.append(c)
                cat_cols.remove(c)
            except Exception:
                pass

        # 1. Interactions (multiply pairs)
        if interactions and len(num_cols) >= 2:
            pairs = []
            for i in range(len(num_cols)):
                for j in range(i + 1, len(num_cols)):
                    pairs.append((num_cols[i], num_cols[j]))
            for a, b in pairs[:10]:  # limit pairs
                name = f"{a}_x_{b}"
                enhanced[name] = df[a] * df[b]
                generated.append(GeneratedFeature(
                    name=name,
                    description=f"Interaction: {a} × {b}",
                    source_columns=[a, b],
                    transform_type="interaction",
                ))

        # 2. Ratios
        if ratios and len(num_cols) >= 2:
            for i in range(min(len(num_cols), 5)):
                for j in range(i + 1, min(len(num_cols), 5)):
                    a, b = num_cols[i], num_cols[j]
                    name = f"{a}_div_{b}"
                    denom = df[b].replace(0, np.nan)
                    enhanced[name] = df[a] / denom
                    generated.append(GeneratedFeature(
                        name=name,
                        description=f"Ratio: {a} / {b}",
                        source_columns=[a, b],
                        transform_type="ratio",
                    ))

        # 3. Transforms (log, sqrt, square)
        if transforms:
            for col in num_cols[:8]:
                s = df[col].dropna()
                if len(s) == 0:
                    continue

                # Log transform (only for positive values)
                if s.min() > 0:
                    name = f"{col}_log"
                    enhanced[name] = np.log1p(df[col])
                    generated.append(GeneratedFeature(
                        name=name,
                        description=f"Log transform: log(1 + {col})",
                        source_columns=[col],
                        transform_type="log",
                    ))

                # Sqrt transform (only for non-negative)
                if s.min() >= 0:
                    name = f"{col}_sqrt"
                    enhanced[name] = np.sqrt(df[col])
                    generated.append(GeneratedFeature(
                        name=name,
                        description=f"Square root of {col}",
                        source_columns=[col],
                        transform_type="sqrt",
                    ))

                # Square
                name = f"{col}_sq"
                enhanced[name] = df[col] ** 2
                generated.append(GeneratedFeature(
                    name=name,
                    description=f"Square of {col}",
                    source_columns=[col],
                    transform_type="polynomial",
                ))

        # 4. Binning
        if binning:
            for col in num_cols[:5]:
                s = df[col].dropna()
                if len(s) < 10:
                    continue
                try:
                    name = f"{col}_binned"
                    enhanced[name] = pd.qcut(df[col], q=5, labels=["Very Low", "Low", "Medium", "High", "Very High"],
                                             duplicates="drop")
                    generated.append(GeneratedFeature(
                        name=name,
                        description=f"Quantile binning of {col} (5 bins)",
                        source_columns=[col],
                        transform_type="bin",
                    ))
                except Exception:
                    pass

        # 5. Date decomposition
        if date_decompose and date_cols:
            for col in date_cols[:3]:
                try:
                    dt = pd.to_datetime(df[col], errors="coerce")
                    for part, attr in [("year", "year"), ("month", "month"), ("day", "day"),
                                       ("dayofweek", "dayofweek"), ("hour", "hour")]:
                        name = f"{col}_{part}"
                        val = getattr(dt.dt, attr, None)
                        if val is not None and not val.isna().all():
                            enhanced[name] = val
                            generated.append(GeneratedFeature(
                                name=name,
                                description=f"Extracted {part} from {col}",
                                source_columns=[col],
                                transform_type="date_decomp",
                            ))
                except Exception:
                    pass

        # Limit total features
        generated = generated[:max_features]
        new_col_names = [g.name for g in generated]
        keep_cols = list(df.columns) + [c for c in new_col_names if c in enhanced.columns]
        enhanced = enhanced[keep_cols]

        # Compute feature importance (correlation-based)
        self._compute_importance(enhanced, generated, num_cols)

        return FeatureEngineeringResult(
            original_columns=len(df.columns),
            generated_features=generated,
            enhanced_df=enhanced,
            total_features=len(enhanced.columns),
        )

    def _compute_importance(self, df: pd.DataFrame, features: List[GeneratedFeature],
                            original_num_cols: List[str]):
        """Compute importance scores for generated features."""
        if not original_num_cols or not features:
            return

        # Use mean absolute correlation with original numeric columns
        num_in_df = [c for c in original_num_cols if c in df.columns]
        if not num_in_df:
            return

        for feat in features:
            if feat.name in df.columns:
                try:
                    s = pd.to_numeric(df[feat.name], errors="coerce")
                    if s.isna().all():
                        feat.importance = 0
                        continue
                    corrs = []
                    for orig in num_in_df:
                        if orig != feat.name:
                            c = abs(s.corr(df[orig]))
                            if not np.isnan(c):
                                corrs.append(c)
                    feat.importance = round(np.mean(corrs) * 100, 1) if corrs else 0
                except Exception:
                    feat.importance = 0


def render_feature_engine_ui(df: pd.DataFrame, lang: str = "ar"):
    """Render Feature Engineering Streamlit UI."""
    st.markdown("""
    <div style="background:linear-gradient(135deg,rgba(6,182,212,0.12),rgba(59,130,246,0.08));
                border:1px solid rgba(6,182,212,0.3); border-radius:16px; padding:1.25rem; margin-bottom:1rem;">
        <h3 style="margin:0; color:#06b6d4;">🔧 Automated Feature Engineering</h3>
        <p style="margin:0.3rem 0 0; color:#94a3b8; font-size:0.88rem;">
            Auto-generate interactions, ratios, transforms, binning, and date decomposition.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Settings
    st.subheader("Configure Feature Generation")
    c1, c2, c3 = st.columns(3)
    with c1:
        do_interactions = st.checkbox("Interactions (A × B)", value=True, key="fe_interactions")
        do_ratios = st.checkbox("Ratios (A / B)", value=True, key="fe_ratios")
    with c2:
        do_transforms = st.checkbox("Transforms (log, sqrt, sq)", value=True, key="fe_transforms")
        do_binning = st.checkbox("Quantile Binning", value=True, key="fe_binning")
    with c3:
        do_dates = st.checkbox("Date Decomposition", value=True, key="fe_dates")
        max_feats = st.slider("Max New Features", 10, 100, 40, key="fe_max")

    if st.button("⚡ Generate Features", key="fe_run", use_container_width=True):
        engine = FeatureEngineer()
        with st.spinner("Engineering features..."):
            result = engine.generate_features(
                df,
                interactions=do_interactions,
                ratios=do_ratios,
                transforms=do_transforms,
                binning=do_binning,
                date_decompose=do_dates,
                max_features=max_feats,
            )
            st.session_state["fe_result"] = result

    result = st.session_state.get("fe_result")
    if result is None:
        st.info("Configure settings and click Generate.")
        return

    # Summary
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Original Columns", result.original_columns)
    c2.metric("Generated Features", len(result.generated_features))
    c3.metric("Total Features", result.total_features)
    c4.metric("Data Rows", f"{len(result.enhanced_df):,}")

    fe_tabs = st.tabs(["📋 Feature List", "📊 Importance", "🔎 Preview"])

    with fe_tabs[0]:
        _render_feature_list(result)

    with fe_tabs[1]:
        _render_importance(result)

    with fe_tabs[2]:
        _render_preview(result)


def _render_feature_list(result: FeatureEngineeringResult):
    """Render the list of generated features."""
    st.subheader(f"Generated Features ({len(result.generated_features)})")

    by_type = {}
    for f in result.generated_features:
        by_type.setdefault(f.transform_type, []).append(f)

    type_icons = {
        "interaction": "✖️", "ratio": "➗", "log": "📐", "sqrt": "√",
        "polynomial": "📈", "bin": "🪣", "date_decomp": "📅", "one_hot": "🔢",
    }

    for t_type, feats in by_type.items():
        icon = type_icons.get(t_type, "🔧")
        st.markdown(f"**{icon} {t_type.replace('_', ' ').title()} ({len(feats)})**")
        data = [{
            "Name": f.name,
            "Description": f.description,
            "Importance": f"{f.importance:.0f}%",
        } for f in feats]
        st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)


def _render_importance(result: FeatureEngineeringResult):
    """Render feature importance chart."""
    st.subheader("Feature Importance Ranking")

    feats_with_score = [f for f in result.generated_features if f.importance > 0]
    if not feats_with_score:
        st.info("No importance data available (need numeric columns for correlation).")
        return

    feats_sorted = sorted(feats_with_score, key=lambda x: x.importance, reverse=True)[:20]
    fi_df = pd.DataFrame([{"Feature": f.name, "Importance": f.importance} for f in feats_sorted])
    fi_df = fi_df.sort_values("Importance", ascending=True)

    fig = px.bar(fi_df, y="Feature", x="Importance", orientation="h",
                 template="plotly_dark", color="Importance",
                 color_continuous_scale=["#1a2340", "#06b6d4"])
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      height=max(300, len(fi_df) * 30),
                      margin=dict(l=20, r=20, t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)


def _render_preview(result: FeatureEngineeringResult):
    """Render preview and download."""
    st.subheader("Enhanced Dataset Preview")
    st.dataframe(result.enhanced_df.head(100), use_container_width=True, hide_index=True)

    csv = result.enhanced_df.to_csv(index=False)
    st.download_button("📥 Download Enhanced Dataset", csv, "enhanced_data.csv", "text/csv",
                       key="fe_download", use_container_width=True)

    # Option to save back to session
    if st.button("💾 Save Enhanced Data to Session", key="fe_save", use_container_width=True):
        st.session_state["cleaned_data"] = result.enhanced_df
        st.success(f"Enhanced dataset saved! ({result.total_features} columns)")
