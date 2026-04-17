"""
Data Comparison Engine
Interactive Before/After visualization with improvement metrics
"""

import pandas as pd
import numpy as np
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots


class DataComparisonEngine:
    """
    Computes and visualizes before/after cleaning metrics.
    Shows improvement percentage and detailed comparison charts.
    """
    
    def __init__(self):
        self.metrics = {}
    
    def compute_before_after_metrics(self, df_before: pd.DataFrame, df_after: pd.DataFrame, logs: pd.DataFrame = None) -> dict:
        """
        Computes detailed before/after statistics.
        """
        if df_before is None or df_after is None:
             return {
                "before": {"nulls": 0, "null_pct": 0, "duplicates": 0, "dup_pct": 0, "rows": 0, "columns": 0, "total_cells": 0},
                "after": {"nulls": 0, "null_pct": 0, "duplicates": 0, "dup_pct": 0, "rows": 0, "columns": 0, "total_cells": 0},
                "improvement": {"quality_improvement_pct": 0, "nulls_fixed": 0, "duplicates_removed": 0, "outliers_handled": 0, "rows_removed": 0, "columns_removed": 0}
            }
            
        metrics = {
            "before": {},
            "after": {},
            "improvement": {}
        }
        
        # === BEFORE METRICS ===
        # Null values
        before_nulls = df_before.isnull().sum().sum()
        before_null_pct = (before_nulls / df_before.size) * 100 if df_before.size > 0 else 0
        
        # Duplicates
        before_dups = df_before.duplicated().sum()
        before_dup_pct = (before_dups / len(df_before)) * 100 if len(df_before) > 0 else 0
        
        # Rows & Columns
        before_rows, before_cols = df_before.shape
        
        metrics["before"] = {
            "nulls": before_nulls,
            "null_pct": round(before_null_pct, 1),
            "duplicates": before_dups,
            "dup_pct": round(before_dup_pct, 1),
            "rows": before_rows,
            "columns": before_cols,
            "total_cells": df_before.size
        }
        
        # === AFTER METRICS ===
        after_nulls = df_after.isnull().sum().sum()
        after_null_pct = (after_nulls / df_after.size) * 100 if df_after.size > 0 else 0
        
        after_dups = df_after.duplicated().sum()
        after_dup_pct = (after_dups / len(df_after)) * 100 if len(df_after) > 0 else 0
        
        after_rows, after_cols = df_after.shape
        
        metrics["after"] = {
            "nulls": after_nulls,
            "null_pct": round(after_null_pct, 1),
            "duplicates": after_dups,
            "dup_pct": round(after_dup_pct, 1),
            "rows": after_rows,
            "columns": after_cols,
            "total_cells": df_after.size
        }
        
        # === IMPROVEMENT CALCULATION ===
        # Quality score improvement
        before_quality = 100 - (before_null_pct * 0.5 + before_dup_pct * 0.5)
        after_quality = 100 - (after_null_pct * 0.5 + after_dup_pct * 0.5)
        
        improvement_pct = after_quality - before_quality
        
        # Extract outliers from logs if available
        outliers_detected = 0
        outliers_handled = 0
        if logs is not None and not logs.empty:
            outlier_rows = logs[logs['Step'].str.contains('Outlier', case=False, na=False)]
            if not outlier_rows.empty:
                try:
                    outliers_detected = outlier_rows['Rows Affected'].sum()
                    outliers_handled = outliers_detected  # Assuming all detected are handled
                except:
                    pass
        
        metrics["improvement"] = {
            "quality_improvement_pct": round(improvement_pct, 1),
            "nulls_fixed": before_nulls - after_nulls,
            "duplicates_removed": before_dups - after_dups,
            "outliers_handled": outliers_handled,
            "rows_removed": before_rows - after_rows,
            "columns_removed": before_cols - after_cols
        }
        
        self.metrics = metrics
        return metrics
    
    def render_comparison_dashboard(self, metrics: dict, lang: str = "ar"):
        """
        Renders interactive Plotly comparison charts.
        
        Args:
            metrics: Dictionary from compute_before_after_metrics
            lang: Language code for labels
        """
        from modules.i18n import t
        
        st.markdown(f"### {t('comparison_title', lang)}")
        
        # Create improvement banner
        improvement = metrics["improvement"]["quality_improvement_pct"]
        
        if improvement > 0:
            banner_color = "#10b981"  # Green
            banner_text = t("improvement_msg", lang, pct=improvement)
        else:
            banner_color = "#f59e0b"  # Orange
            banner_text = t("improvement_msg", lang, pct=0)
        
        st.markdown(f"""
        <div style="
            background: linear-gradient(135deg, {banner_color}22 0%, {banner_color}11 100%);
            border: 2px solid {banner_color};
            border-radius: 16px;
            padding: 20px;
            text-align: center;
            margin: 20px 0;
        ">
            <span style="font-size: 1.5rem; font-weight: bold; color: {banner_color};">
                {banner_text}
            </span>
        </div>
        """, unsafe_allow_html=True)
        
        # Side-by-side comparison cards
        col1, col2 = st.columns(2)
        
        with col1:
            self._render_metric_card(
                title=t("before_cleaning", lang),
                nulls=metrics["before"]["null_pct"],
                dups=metrics["before"]["duplicates"],
                rows=metrics["before"]["rows"],
                color="#ef4444",  # Red
                lang=lang
            )
        
        with col2:
            self._render_metric_card(
                title=t("after_cleaning", lang),
                nulls=metrics["after"]["null_pct"],
                dups=metrics["after"]["duplicates"],
                rows=metrics["after"]["rows"],
                color="#10b981",  # Green
                lang=lang
            )
        
        # Plotly comparison chart
        self._render_comparison_chart(metrics, lang)
    
    def _render_metric_card(self, title: str, nulls: float, dups: int, rows: int, color: str, lang: str):
        """Renders a single metric card."""
        from modules.i18n import t
        
        st.markdown(f"""
        <div style="
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            border: 2px solid {color};
            border-radius: 16px;
            padding: 25px;
            text-align: center;
        ">
            <h3 style="color: {color}; margin-bottom: 20px;">{title}</h3>
            <div style="display: flex; justify-content: space-around; flex-wrap: wrap;">
                <div style="margin: 10px;">
                    <div style="color: #888; font-size: 0.9rem;">{t('nulls', lang)}</div>
                    <div style="color: #fff; font-size: 1.8rem; font-weight: bold;">{nulls}%</div>
                </div>
                <div style="margin: 10px;">
                    <div style="color: #888; font-size: 0.9rem;">{t('duplicates', lang)}</div>
                    <div style="color: #fff; font-size: 1.8rem; font-weight: bold;">{dups:,}</div>
                </div>
                <div style="margin: 10px;">
                    <div style="color: #888; font-size: 0.9rem;">{t('rows', lang)}</div>
                    <div style="color: #fff; font-size: 1.8rem; font-weight: bold;">{rows:,}</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    def _render_comparison_chart(self, metrics: dict, lang: str):
        """Renders a Plotly bar chart comparing before/after."""
        from modules.i18n import t
        
        categories = [t("nulls", lang), t("duplicates", lang)]
        before_vals = [metrics["before"]["null_pct"], metrics["before"]["dup_pct"]]
        after_vals = [metrics["after"]["null_pct"], metrics["after"]["dup_pct"]]
        
        fig = go.Figure()
        
        # Before bars
        fig.add_trace(go.Bar(
            name=t("before_cleaning", lang),
            x=categories,
            y=before_vals,
            marker_color='#ef4444',
            text=[f'{v}%' for v in before_vals],
            textposition='outside'
        ))
        
        # After bars
        fig.add_trace(go.Bar(
            name=t("after_cleaning", lang),
            x=categories,
            y=after_vals,
            marker_color='#10b981',
            text=[f'{v}%' for v in after_vals],
            textposition='outside'
        ))
        
        fig.update_layout(
            barmode='group',
            title=dict(
                text=t("comparison_title", lang),
                font=dict(size=18, color='white')
            ),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='white'),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
                font=dict(color='white')
            ),
            yaxis=dict(
                title="%",
                gridcolor='rgba(255,255,255,0.1)',
                range=[0, max(before_vals + after_vals) * 1.3 + 5]
            ),
            xaxis=dict(
                gridcolor='rgba(255,255,255,0.1)'
            ),
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True, key="comparison_chart_unique")
    
    def calculate_improvement_score(self, metrics: dict) -> float:
        """
        Returns overall improvement percentage.
        
        Args:
            metrics: Dictionary from compute_before_after_metrics
            
        Returns:
            Float percentage of improvement
        """
        return metrics.get("improvement", {}).get("quality_improvement_pct", 0)
