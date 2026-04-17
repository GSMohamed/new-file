"""
Visualization Recommendation Engine
Analyzes data types, cardinality, and distributions to recommend optimal chart types.
Inspired by Draco / VizML.
"""

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
import streamlit as st


@dataclass
class ChartRecommendation:
    """A single chart recommendation."""
    chart_type: str
    title: str
    columns: List[str]
    score: float  # 0-100
    reason: str
    category: str  # distribution, relationship, comparison, composition, trend


CHART_REGISTRY = {
    "histogram": {"icon": "📊", "name": "Histogram", "category": "distribution"},
    "box": {"icon": "📦", "name": "Box Plot", "category": "distribution"},
    "violin": {"icon": "🎻", "name": "Violin Plot", "category": "distribution"},
    "scatter": {"icon": "⚬", "name": "Scatter Plot", "category": "relationship"},
    "heatmap": {"icon": "🔥", "name": "Correlation Heatmap", "category": "relationship"},
    "bar": {"icon": "📊", "name": "Bar Chart", "category": "comparison"},
    "pie": {"icon": "🥧", "name": "Pie Chart", "category": "composition"},
    "treemap": {"icon": "🌲", "name": "Treemap", "category": "composition"},
    "line": {"icon": "📈", "name": "Line Chart", "category": "trend"},
    "area": {"icon": "📉", "name": "Area Chart", "category": "trend"},
    "sunburst": {"icon": "☀️", "name": "Sunburst", "category": "composition"},
    "strip": {"icon": "🔸", "name": "Strip Plot", "category": "distribution"},
    "pair": {"icon": "🔗", "name": "Pair Plot", "category": "relationship"},
}


class VizRecommender:
    """Recommends best visualizations for given data."""

    def recommend(self, df: pd.DataFrame, max_recommendations: int = 12) -> List[ChartRecommendation]:
        """Generate chart recommendations."""
        recommendations = []

        num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
        date_cols = [c for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c])]

        # Try to detect date-like object columns
        for c in cat_cols[:]:
            try:
                pd.to_datetime(df[c].dropna().head(20), errors="raise")
                date_cols.append(c)
                cat_cols.remove(c)
            except Exception:
                pass

        # === Distribution charts ===
        for col in num_cols[:6]:
            recommendations.append(ChartRecommendation(
                chart_type="histogram",
                title=f"Distribution of {col}",
                columns=[col],
                score=85,
                reason=f"Shows the frequency distribution of numeric column '{col}'",
                category="distribution",
            ))

        if len(num_cols) >= 1:
            recommendations.append(ChartRecommendation(
                chart_type="box",
                title="Box Plot Comparison",
                columns=num_cols[:8],
                score=80,
                reason="Compare distributions and detect outliers across numeric columns",
                category="distribution",
            ))

        # === Relationship charts ===
        if len(num_cols) >= 2:
            # Best scatter pair (highest absolute correlation)
            corr = df[num_cols].corr()
            best_pair = None
            best_corr = 0
            for i in range(len(num_cols)):
                for j in range(i + 1, len(num_cols)):
                    c = abs(corr.iloc[i, j])
                    if c > best_corr:
                        best_corr = c
                        best_pair = (num_cols[i], num_cols[j])

            if best_pair:
                recommendations.append(ChartRecommendation(
                    chart_type="scatter",
                    title=f"{best_pair[0]} vs {best_pair[1]}",
                    columns=list(best_pair),
                    score=90,
                    reason=f"Strongest correlation (r={best_corr:.2f}) — scatter reveals the relationship",
                    category="relationship",
                ))

            if len(num_cols) >= 3:
                recommendations.append(ChartRecommendation(
                    chart_type="heatmap",
                    title="Correlation Heatmap",
                    columns=num_cols,
                    score=88,
                    reason="Reveals all pairwise correlations between numeric features",
                    category="relationship",
                ))

            if 2 <= len(num_cols) <= 5:
                recommendations.append(ChartRecommendation(
                    chart_type="pair",
                    title="Pair Plot",
                    columns=num_cols[:5],
                    score=75,
                    reason="Matrix of scatter plots for comprehensive relationship analysis",
                    category="relationship",
                ))

        # === Comparison charts (categorical) ===
        for col in cat_cols[:4]:
            n_unique = df[col].nunique()
            if 2 <= n_unique <= 15:
                recommendations.append(ChartRecommendation(
                    chart_type="bar",
                    title=f"Category Counts: {col}",
                    columns=[col],
                    score=82,
                    reason=f"'{col}' has {n_unique} categories — bar chart shows comparison",
                    category="comparison",
                ))

        # === Composition charts ===
        for col in cat_cols[:3]:
            n_unique = df[col].nunique()
            if 2 <= n_unique <= 8:
                recommendations.append(ChartRecommendation(
                    chart_type="pie",
                    title=f"Composition: {col}",
                    columns=[col],
                    score=70,
                    reason=f"'{col}' has {n_unique} categories — pie shows proportional composition",
                    category="composition",
                ))

        if len(cat_cols) >= 2:
            c1, c2 = cat_cols[0], cat_cols[1]
            if df[c1].nunique() <= 10 and df[c2].nunique() <= 10:
                recommendations.append(ChartRecommendation(
                    chart_type="sunburst",
                    title=f"Sunburst: {c1} → {c2}",
                    columns=[c1, c2],
                    score=72,
                    reason="Hierarchical composition view of two categorical columns",
                    category="composition",
                ))

        # === Trend charts (date columns) ===
        if date_cols and num_cols:
            date_col = date_cols[0]
            val_col = num_cols[0]
            recommendations.append(ChartRecommendation(
                chart_type="line",
                title=f"Trend: {val_col} over {date_col}",
                columns=[date_col, val_col],
                score=92,
                reason="Time series trend visualization",
                category="trend",
            ))

        # Cat + Num: grouped bar
        if cat_cols and num_cols:
            cat_ = cat_cols[0]
            num_ = num_cols[0]
            if df[cat_].nunique() <= 12:
                recommendations.append(ChartRecommendation(
                    chart_type="bar",
                    title=f"Average {num_} by {cat_}",
                    columns=[cat_, num_],
                    score=85,
                    reason=f"Compare mean '{num_}' across '{cat_}' categories",
                    category="comparison",
                ))

        # Sort by score
        recommendations.sort(key=lambda x: x.score, reverse=True)
        return recommendations[:max_recommendations]

    def generate_chart(self, df: pd.DataFrame, rec: ChartRecommendation) -> Optional[go.Figure]:
        """Generate a Plotly figure for a recommendation."""
        try:
            if rec.chart_type == "histogram" and len(rec.columns) == 1:
                fig = px.histogram(df, x=rec.columns[0], template="plotly_dark",
                                   color_discrete_sequence=["#3b82f6"])

            elif rec.chart_type == "box":
                fig = px.box(df, y=rec.columns, template="plotly_dark")

            elif rec.chart_type == "scatter" and len(rec.columns) == 2:
                fig = px.scatter(df, x=rec.columns[0], y=rec.columns[1],
                                 template="plotly_dark", opacity=0.6,
                                 color_discrete_sequence=["#8b5cf6"],
                                 trendline="ols")

            elif rec.chart_type == "heatmap":
                corr = df[rec.columns].corr()
                fig = go.Figure(data=go.Heatmap(
                    z=corr.values, x=corr.columns.tolist(), y=corr.columns.tolist(),
                    colorscale="RdBu_r", zmid=0,
                    text=np.round(corr.values, 2), texttemplate="%{text}",
                ))
                fig.update_layout(template="plotly_dark")

            elif rec.chart_type == "bar" and len(rec.columns) == 1:
                vc = df[rec.columns[0]].value_counts().head(15)
                fig = px.bar(x=vc.index.astype(str), y=vc.values, template="plotly_dark",
                             color_discrete_sequence=["#10b981"],
                             labels={"x": rec.columns[0], "y": "Count"})

            elif rec.chart_type == "bar" and len(rec.columns) == 2:
                grouped = df.groupby(rec.columns[0])[rec.columns[1]].mean().reset_index()
                fig = px.bar(grouped, x=rec.columns[0], y=rec.columns[1],
                             template="plotly_dark", color_discrete_sequence=["#06b6d4"])

            elif rec.chart_type == "pie" and len(rec.columns) == 1:
                vc = df[rec.columns[0]].value_counts().head(10)
                fig = px.pie(values=vc.values, names=vc.index.astype(str), template="plotly_dark",
                             color_discrete_sequence=px.colors.qualitative.Set3)

            elif rec.chart_type == "line" and len(rec.columns) == 2:
                plot_df = df[[rec.columns[0], rec.columns[1]]].dropna().sort_values(rec.columns[0])
                fig = px.line(plot_df, x=rec.columns[0], y=rec.columns[1],
                              template="plotly_dark", color_discrete_sequence=["#ec4899"])

            elif rec.chart_type == "sunburst" and len(rec.columns) == 2:
                fig = px.sunburst(df.dropna(subset=rec.columns), path=rec.columns,
                                  template="plotly_dark")

            elif rec.chart_type == "violin" and len(rec.columns) == 1:
                fig = px.violin(df, y=rec.columns[0], template="plotly_dark",
                                color_discrete_sequence=["#f59e0b"])

            elif rec.chart_type == "pair":
                from plotly.subplots import make_subplots
                cols = rec.columns[:4]
                n = len(cols)
                fig = make_subplots(rows=n, cols=n, shared_xaxes=False, shared_yaxes=False)
                for i in range(n):
                    for j in range(n):
                        if i == j:
                            fig.add_trace(
                                go.Histogram(x=df[cols[i]], marker_color="#3b82f6",
                                             showlegend=False), row=i+1, col=j+1)
                        else:
                            fig.add_trace(
                                go.Scatter(x=df[cols[j]], y=df[cols[i]], mode="markers",
                                           marker=dict(size=3, color="#8b5cf6", opacity=0.5),
                                           showlegend=False), row=i+1, col=j+1)
                fig.update_layout(template="plotly_dark", height=600)

            else:
                return None

            fig.update_layout(
                title=dict(text=rec.title, font=dict(size=14)),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                margin=dict(l=30, r=30, t=50, b=30),
                height=400,
            )
            return fig

        except Exception:
            return None


def render_viz_recommender_ui(df: pd.DataFrame, lang: str = "ar"):
    """Render Viz Recommender Streamlit UI."""
    st.markdown("""
    <div style="background:linear-gradient(135deg,rgba(236,72,153,0.12),rgba(139,92,246,0.08));
                border:1px solid rgba(236,72,153,0.3); border-radius:16px; padding:1.25rem; margin-bottom:1rem;">
        <h3 style="margin:0; color:#ec4899;">🎨 Smart Visualization Recommender</h3>
        <p style="margin:0.3rem 0 0; color:#94a3b8; font-size:0.88rem;">
            AI-powered chart recommendations based on your data structure and patterns.
        </p>
    </div>
    """, unsafe_allow_html=True)

    engine = VizRecommender()

    with st.spinner("Analyzing data for chart recommendations..."):
        recommendations = engine.recommend(df)

    if not recommendations:
        st.warning("No recommendations could be generated for this dataset.")
        return

    # Category filter
    categories = list(set(r.category for r in recommendations))
    selected_cats = st.multiselect("Filter by Category", categories, default=categories,
                                   key="viz_rec_cats")

    filtered = [r for r in recommendations if r.category in selected_cats]

    # Render recommendations in grid
    cols_per_row = 2
    for i in range(0, len(filtered), cols_per_row):
        cols = st.columns(cols_per_row)
        for j, rec in enumerate(filtered[i:i + cols_per_row]):
            with cols[j]:
                info = CHART_REGISTRY.get(rec.chart_type, {})
                icon = info.get("icon", "📊")
                cat_colors = {
                    "distribution": "#3b82f6",
                    "relationship": "#8b5cf6",
                    "comparison": "#10b981",
                    "composition": "#f59e0b",
                    "trend": "#ec4899",
                }
                cat_color = cat_colors.get(rec.category, "#64748b")

                st.markdown(f"""
                <div style="background:rgba(21,29,50,0.65); border:1px solid rgba(99,102,241,0.2);
                            border-radius:12px; padding:1rem; margin-bottom:0.5rem;">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <span style="font-size:1.1rem; font-weight:600; color:#f1f5f9;">
                            {icon} {rec.title}
                        </span>
                        <span style="background:{cat_color}22; color:{cat_color}; border:1px solid {cat_color}44;
                                     border-radius:12px; padding:0.2rem 0.6rem; font-size:0.7rem; font-weight:600;">
                            {rec.category.title()}
                        </span>
                    </div>
                    <p style="color:#94a3b8; font-size:0.8rem; margin:0.4rem 0 0;">{rec.reason}</p>
                    <div style="margin-top:0.5rem;">
                        <span style="color:#64748b; font-size:0.75rem;">Score: </span>
                        <span style="color:#10b981; font-weight:700;">{rec.score}/100</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                fig = engine.generate_chart(df, rec)
                if fig:
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.caption("Preview not available")
