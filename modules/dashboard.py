"""
Dashboard Engine Module
Renders persona-based dashboards with dynamic charts from AI blueprints.
"""
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np
import streamlit as st
from modules.i18n import t


class DashboardEngine:
    """Renders dynamic persona-based dashboards."""
    
    def __init__(self):
        pass
    
    def render_persona_dashboard(self, df: pd.DataFrame, ai_blueprint: dict, persona: str = "Manager"):
        """
        Main entry point: Render dashboard based on AI blueprint and persona.
        """
        if df is None or df.empty:
            st.warning("No data available for dashboard.")
            return
            
        if "error" in ai_blueprint:
            st.error(f"AI Blueprint Error: {ai_blueprint.get('error')}")
            self.render_fallback_dashboard(df, persona)
            return
        
        # Map persona to view key
        persona_clean = persona.strip().title()
        
        view_key_map = {
            "Manager": "manager_view",
            "Analyst": "analyst_view", 
            "Employee": "employee_view",
            "Executive": "manager_view",
            "Data Scientist": "analyst_view"
        }
        
        view_key = view_key_map.get(persona_clean, "manager_view")
        
        # Try to get view data
        layout = ai_blueprint.get("dashboard_layout", {})
        view_data = layout.get(view_key, {})
        if not view_data or not view_data.get("visuals"):
            view_data = ai_blueprint.get(view_key, {})
        
        # Header
        domain = ai_blueprint.get("domain", "Business Intelligence")
        st.subheader(f"{persona} Dashboard: {domain}")
        st.caption(view_data.get("summary", "Data-driven insights"))
        
        st.divider()
        
        if persona_clean == "Manager":
            tab1, tab2, tab3 = st.tabs(["Summary", "Market Analysis", "Quality & Specs"])
            
            with tab1:
                # 1. Premium KPI Cards
                st.markdown("### Executive Performance Snapshot")
                
                # Dynamic Premium KPIs - Loop through ALL financial/key metrics
                financial_cols = [c for c in df.select_dtypes(include=[np.number]).columns if self._is_financial(c)]
                other_key_cols = [c for c in df.columns if 'id' in c.lower() or 'code' in c.lower()]
                
                # Consolidate KPIs: Financial Sums + ID Counts
                kpi_list = []
                for col in financial_cols:
                     kpi_list.append({"label": f"Total {col}", "value": f"${df[col].sum():,.2f}"})
                     kpi_list.append({"label": f"Avg {col}", "value": f"${df[col].mean():,.2f}"})
                
                for col in other_key_cols:
                     kpi_list.append({"label": f"Unique {col}", "value": f"{df[col].nunique():,}"})
                     
                if not kpi_list:
                     # Fallback if no obvious KPIs
                     kpi_list.append({"label": "Total Records", "value": f"{len(df):,}"})
                     kpi_list.append({"label": "Data Volume", "value": f"{df.size:,}"})

                # Display in Grid of 3
                for i in range(0, len(kpi_list), 3):
                    cols = st.columns(3)
                    for j in range(3):
                        if i + j < len(kpi_list):
                            k = kpi_list[i+j]
                            with cols[j]:
                                st.metric(k['label'], k['value'])
                
                st.divider()
                
                # 2. Key Visuals (Summary) - Strategic Trends
                st.markdown("### Strategic Trends")
                visuals = self._generate_auto_insights(df, persona, filter_type="Summary")
                self._render_visuals(df, visuals[:4], persona, key_suffix="summary") # Top 4 for summary

            with tab2:
                st.markdown("### Market & Category Analysis")
                visuals = self._generate_auto_insights(df, persona, filter_type="Market")
                self._render_visuals(df, visuals, persona, key_suffix="market")

            with tab3:
                st.markdown("### Product Quality & Specifications")
                visuals = self._generate_auto_insights(df, persona_clean, filter_type="Quality")
                self._render_visuals(df, visuals, persona_clean, key_suffix="quality")

        elif persona_clean == "Analyst":
            tab1, tab2, tab3, tab4 = st.tabs(["Correlation Map", "Statistical Distribution", "Free Explorer", "Deep Dive"])
            
            with tab1:
                num_cols = df.select_dtypes(include=[np.number]).columns
                if len(num_cols) > 1:
                    st.markdown("### Statistical Relationship Map")
                    cols = st.columns([2, 1])
                    with cols[0]:
                        corr_matrix = df[num_cols].corr()
                        fig = px.imshow(corr_matrix, text_auto=True, aspect="auto", color_continuous_scale="RdBu_r", zmin=-1, zmax=1)
                        fig.update_layout(height=450)
                        st.plotly_chart(fig, use_container_width=True, key="analyst_heatmap_tab")
                    
                    with cols[1]:
                        st.markdown("#### Top Drivers")
                        pairs = corr_matrix.abs().stack().reset_index()
                        pairs.columns = ['Variable A', 'Variable B', 'Strength']
                        pairs = pairs[pairs['Variable A'] < pairs['Variable B']]
                        pairs = pairs.sort_values('Strength', ascending=False)
                        top_pairs = pairs.head(8)
                        
                        table_rows = []
                        for _, row in top_pairs.iterrows():
                            v1, v2 = row['Variable A'], row['Variable B']
                            real_corr = corr_matrix.loc[v1, v2]
                            table_rows.append({"Relationship": f"{v1} <-> {v2}", "Corr": f"{real_corr:.2f}", "Dir": "Positive" if real_corr > 0 else "Negative"})
                        st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)

            with tab2:
                st.markdown("### Distribution & Outlier Analysis")
                visuals = self._generate_auto_insights(df, persona, filter_type="Statistical")
                self._render_visuals(df, visuals, persona, key_suffix="statistical")

            with tab3:
                self.render_manual_explorer(df, persona)

            with tab4:
                self.render_deep_dive(df)

        elif persona_clean == "Employee":
            tab1, tab2, tab3 = st.tabs(["Task List", "Product Details", "Operational Performance"])
            
            with tab1:
                st.markdown("### Operations & Volume")
                visuals = self._generate_auto_insights(df, persona_clean, filter_type="Operational")
                self._render_visuals(df, visuals, persona_clean, key_suffix="operational")

            with tab2:
                st.markdown("### Product Specifications")
                visuals = self._generate_auto_insights(df, persona_clean, filter_type="Product")
                self._render_visuals(df, visuals, persona_clean, key_suffix="product")

            with tab3:
                st.markdown("### Operational Efficiency")
                # Filter to non-financial metrics only
                kpis = [k for k in view_data.get("kpis", []) if not any(x in k.get('name','').lower() for x in ['revenue', 'profit', 'sales'])]
                if kpis:
                    kpi_cols = st.columns(len(kpis))
                    for i, k in enumerate(kpis):
                        with kpi_cols[i]:
                            st.metric(k['name'], self._try_calculate_kpi(df, k.get('formula','')))
                else:
                    st.info("Daily performance metrics are hidden due to Revenue Privacy.")

    def _find_best_col(self, df: pd.DataFrame, keywords: list) -> str:
        """Helper to find the first column matching keywords."""
        for col in df.columns:
            if any(k in col.lower() for k in keywords):
                return col
        return None

    def _is_financial(self, col: str) -> bool:
        """Determines if a column is financial based on keywords."""
        l_col = col.lower()
        financial_keywords = ['revenue', 'sales', 'profit', 'cost', 'amount', 'price', 'margin', 'budget', 'value', 'income', 'spend']
        return any(k in l_col for k in financial_keywords)

    def _get_agg_label(self, col: str, persona: str) -> tuple:
        """Returns (aggregation_func, label_prefix) based on persona and column type."""
        if persona == "Employee":
            return "count", "Count"
            
        l_col = col.lower()
        if "price" in l_col or "rate" in l_col or "average" in l_col or "avg" in l_col:
            return "mean", "Average"
        if self._is_financial(col):
            return "sum", "Total"
        return "count", "Count"

    def _is_chartable(self, df: pd.DataFrame, col: str) -> bool:
        """
        Determines if a column is suitable for charting based on STRICT PIL rules.
        Blocks:
        1. Name Patterns: id, order, key, ref, code, token etc. (STRICT MODE)
        2. Unique Identifiers: nunique == len(df).
        3. Constants: nunique <= 1.
        """
        col_lower = col.lower()
        forbidden_terms = ['id', 'order', 'uuid', 'serial', 'card', 'key', 'ref', 'code', 'token', 'pass', 'ssn', 'number', 'no']
        
        # 1. Name Pattern Filter
        # Catch patterns like "user_id", "id_number", "Customer Id", or just "Id"
        for term in forbidden_terms:
            if term == col_lower: return False # Exact match
            if f"_{term}" in col_lower: return False # Suffix (user_id)
            if f"{term}_" in col_lower: return False # Prefix (id_number)
            if f" {term}" in col_lower: return False # Suffix (Customer Id)
            if f"{term} " in col_lower: return False # Prefix (Id Name)
            
        # 2. Constant Value Filter
        if df[col].nunique() <= 1:
            return False
            
        # 3. Unique Identifier Check
        # If it's string and unique -> Definitely ID
        if df[col].nunique() == len(df):
            if pd.api.types.is_numeric_dtype(df[col]):
                 # Numeric unique might be index, but could be small dataset value.
                 if len(df) > 50: return False
            else:
                 return False
                
        return True

    def _generate_auto_insights(self, df: pd.DataFrame, persona: str, filter_type: str = "All") -> list:
        """
        Generates a comprehensive list of charts covering all columns.
        """
        insights = []
        skip_cols = set()
        
        # 1. Zero Variance Filter
        constant_cols = [c for c in df.columns if df[c].nunique() <= 1]
        skip_cols.update(constant_cols)
            
        # 2. Strict ID/Identifier Filter
        for col in df.columns:
            if col in skip_cols: continue
            if not self._is_chartable(df, col):
                skip_cols.add(col)
                
        # --- KEYWORD CATEGORIES ---
        market_keywords = ['brand', 'market', 'region', 'style', 'category', 'type', 'group', 'pattern']
        quality_keywords = ['material', 'waterproof', 'color', 'quality', 'spec', 'finish', 'fabric', 'durability']
        operational_keywords = ['status', 'count', 'task', 'id', 'user', 'employee', 'daily'] # broad op
        financial_keywords = ['revenue', 'sales', 'profit', 'cost', 'amount', 'price', 'margin']
        
        # 3. Numeric Analysis (Distributions) - Analyst Only - Statistical Tab
        if persona == "Analyst" and filter_type in ["All", "Statistical"]:
            num_cols = [c for c in df.select_dtypes(include=[np.number]).columns if c not in skip_cols]
            cat_cols = [c for c in df.select_dtypes(include=['object', 'category']).columns if c not in skip_cols and df[c].nunique() < 15]
            
            for col in num_cols:
                agg_method, agg_label = self._get_agg_label(col, persona)
                insights.append({"title": f"{agg_label} {col} Distribution", "type": "histogram", "columns": [col], "insight": f"Values range: {df[col].min()} to {df[col].max()}."})
                
                # Enhanced Box Plot: Category vs Financial Numeric
                if self._is_financial(col) and cat_cols:
                    best_cat = cat_cols[0]
                    insights.append({
                        "title": f"Distribution of {col} by {best_cat}", 
                        "type": "box", 
                        "columns": [best_cat, col], 
                        "insight": f"Outlier detection of {col} across {best_cat}."
                    })
                else:
                    insights.append({"title": f"Box Plot of {col}", "type": "box", "columns": [col], "insight": "Outlier detection"})
            
        # 4. Categorical Analysis
        for col in df.select_dtypes(include=['object', 'category']).columns:
            if col in skip_cols: continue
            if df[col].nunique() > 25: continue 
            
            l_col = col.lower()
            
            # Tab Filtering Logic
            col_type = "Other"
            if any(x in l_col for x in market_keywords): col_type = "Market"
            elif any(x in l_col for x in quality_keywords): col_type = "Quality"
            elif any(x in l_col for x in operational_keywords): col_type = "Operational"
            if col_type == "Other" and persona == "Employee": col_type = "Product" 

            if filter_type != "All" and filter_type != col_type and filter_type != "Summary" and filter_type != "Market":
                continue

            financial_cols = [c for c in df.select_dtypes(include=[np.number]).columns if self._is_financial(c) and c not in skip_cols]
            
            if (persona == "Manager" or persona == "Analyst") and financial_cols:
                for f_col in financial_cols[:2]: 
                    agg_method, agg_label = self._get_agg_label(f_col, persona)
                    insights.append({
                        "title": f"{agg_label} {f_col} by {col}",
                        "type": "bar",
                        "columns": [col, f_col],
                        "insight": f"Analysis of {agg_label} {f_col} distribution across {col}."
                    })
            else:
                insights.append({
                    "title": f"Count of records by {col}",
                    "type": "bar",
                    "columns": [col],
                    "insight": f"Frequency distribution for {col}."
                })
            
        # 5. Time Series Analysis
        time_cols = df.select_dtypes(include=['datetime', 'datetimetz']).columns
        date_obj_cols = [c for c in df.columns if 'date' in c.lower() and c not in skip_cols and c not in time_cols]
        all_time_candidates = list(time_cols) + date_obj_cols
        
        num_cols = [c for c in df.select_dtypes(include=[np.number]).columns if c not in skip_cols]
        canonical_time_cols = [c for c in df.columns if '(Canonical)' in c]

        for t_col in all_time_candidates:
            if t_col in skip_cols: continue
            if canonical_time_cols and t_col not in canonical_time_cols and persona != "Analyst": continue

            for val_col in num_cols:
                if val_col in t_col or t_col in val_col: continue
                l_val = val_col.lower()
                is_financial = self._is_financial(val_col)
                
                if persona == "Employee" and is_financial: continue
                if filter_type == "Summary" and not is_financial: continue
                if filter_type != "All" and filter_type != "Summary": continue

                agg_method, agg_label = self._get_agg_label(val_col, persona)
                insights.append({
                    "title": f"{agg_label} {val_col} Trend over Time",
                    "type": "line",
                    "columns": [t_col, val_col],
                    "insight": f"Tracking {agg_label} {val_col} movement over {t_col}."
                })
        
        return insights
    
    def _try_calculate_kpi(self, df: pd.DataFrame, formula: str) -> str:
        """
        Attempt to calculate a KPI from its formula.
        """
        try:
            if "df[" in formula and "]" in formula:
                result = eval(formula, {"df": df, "__builtins__": {}})
                if isinstance(result, (int, float)):
                    return f"{result:,.2f}"
                return str(result)
            
            if "len(df)" in formula:
                return f"{len(df):,}"
            
            formula_lower = formula.lower()
            for col in df.columns:
                if col.lower() in formula_lower:
                    if "sum" in formula_lower:
                        val = df[col].sum()
                        return f"{val:,.2f}" if isinstance(val, (int, float)) else str(val)
                    elif "mean" in formula_lower or "average" in formula_lower:
                        val = df[col].mean()
                        return f"{val:,.2f}" if isinstance(val, (int, float)) else str(val)
                    elif "count" in formula_lower:
                        return f"{len(df):,}"
                    elif "max" in formula_lower:
                        val = df[col].max()
                        return f"{val:,.2f}" if isinstance(val, (int, float)) else str(val)
                    elif "min" in formula_lower:
                        val = df[col].min()
                        return f"{val:,.2f}" if isinstance(val, (int, float)) else str(val)
            
            return "N/A"
        except Exception as e:
            return "N/A"
    
    def render_universal_dashboard(self, df: pd.DataFrame, metrics: list = None, lang: str = "en", show_controls: bool = False):
        """
        Renders a 360-degree Universal Dashboard with dynamic additions.
        """
        # 1. Initialize State
        if 'univ_kpis' not in st.session_state:
            if not metrics:
                num_cols = df.select_dtypes(include=[np.number]).columns
                kpi_cols = [c for c in num_cols if self._is_chartable(df, c) and not c.lower().endswith("id")]
                metrics = [{"name": c, "formatted": f"{df[c].sum():,.2f}", "algorithm": "Sum", "value": df[c].sum()} for c in kpi_cols[:12]]
            st.session_state['univ_kpis'] = metrics if metrics else []
            
        if 'univ_charts' not in st.session_state:
            default_charts = []
            # Trends
            time_cols = df.select_dtypes(include=['datetime', 'datetimetz']).columns
            date_obj_cols = [c for c in df.columns if 'date' in c.lower() and c not in time_cols]
            all_time = list(time_cols) + date_obj_cols
            if all_time and st.session_state['univ_kpis']:
                primary_time = all_time[0]
                top_metrics = [m for m in st.session_state['univ_kpis'] if isinstance(m.get('value'), (int, float, np.number))][:3]
                for i, m in enumerate(top_metrics):
                    default_charts.append({"x": primary_time, "y": m['name'], "type": "area", "title": f"{m['name']} Evolution"})
            
            # Categories
            cat_cols = [c for c in df.select_dtypes(include=['object', 'category']).columns if df[c].nunique() > 1 and df[c].nunique() < 50]
            if cat_cols and st.session_state['univ_kpis']:
                for i, cat in enumerate(cat_cols[:2]):
                    m_idx = i % len(st.session_state['univ_kpis'])
                    m_name = st.session_state['univ_kpis'][m_idx]['name']
                    default_charts.append({"x": cat, "y": m_name, "type": "bar", "title": f"{m_name} by {cat}"})
            
            st.session_state['univ_charts'] = default_charts

        # --- Dashboard Controls ---
        if show_controls:
            c1, c2, c3 = st.sidebar.columns(3) # Use sidebar or top
            with st.expander("Custom Dashboard Builder", expanded=True):
                col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 1])
                
                with col_btn1:
                    with st.popover("Add New Chart"):
                        new_type = st.selectbox("Chart Type", ["Bar", "Line", "Area", "Pie", "Scatter"], key="new_chart_type")
                        new_x = st.selectbox("X-Axis", df.columns, key="new_chart_x")
                        new_y = st.selectbox("Y-Axis", df.select_dtypes(include=[np.number]).columns, key="new_chart_y")
                        new_title = st.text_input("Chart Title", value=f"{new_y} Analysis", key="new_chart_title")
                        if st.button("Add to Dashboard", key="btn_add_chart"):
                            st.session_state['univ_charts'].append({"x": new_x, "y": new_y, "type": new_type.lower(), "title": new_title})
                            st.rerun()

                with col_btn2:
                    with st.popover("Add KPI Card"):
                        kpi_col = st.selectbox("Measure Column", df.select_dtypes(include=[np.number]).columns, key="new_kpi_col")
                        kpi_agg = st.selectbox("Aggregation", ["Sum", "Average", "Count", "Min", "Max"], key="new_kpi_agg")
                        kpi_title = st.text_input("KPI Name", value=f"{kpi_agg} of {kpi_col}", key="new_kpi_title")
                        if st.button("Add KPI", key="btn_add_kpi"):
                            val = df[kpi_col].agg(kpi_agg.lower())
                            fmt = f"{val:,.2f}" if val > 1000 else f"{val:.2f}"
                            st.session_state['univ_kpis'].append({"name": kpi_title, "formatted": fmt, "algorithm": kpi_agg, "value": val})
                            st.rerun()
                
                with col_btn3:
                    if st.button("Reset Dashboard", type="primary"):
                        del st.session_state['univ_kpis']
                        del st.session_state['univ_charts']
                        st.rerun()

        # 2. Render Performance Matrix (KPI Wall)
        st.markdown("### Key Performance Matrix")
        if st.session_state['univ_kpis']:
            kpi_list = st.session_state['univ_kpis']
            for i in range(0, len(kpi_list), 4):
                cols = st.columns(4)
                for j in range(4):
                    if i + j < len(kpi_list):
                        m = kpi_list[i+j]
                        with cols[j]:
                            st.metric(label=m['name'], value=m['formatted'])
                            st.caption(f"Method: {m.get('algorithm', 'Auto')}")
                            if show_controls:
                                if st.button("Delete", key=f"del_kpi_{i+j}"):
                                    st.session_state['univ_kpis'].pop(i+j)
                                    st.rerun()
        else:
            st.info("No metrics available. Use Edit Mode to add some.")
            
        st.divider()

        # 3. Render Dynamic Visuals
        st.markdown("### Logic & Reasoning Engine")
        charts = st.session_state['univ_charts']
        
        for i, chart in enumerate(charts):
            with st.container():
                st.markdown(f"#### {chart.get('title', 'Analysis View')}")
                self.render_interactive_chart(
                    df, 
                    default_y=chart['y'], 
                    default_x=chart['x'], 
                    chart_type=chart['type'], 
                    key_prefix=f"univ_dyn_{i}", 
                    lang=lang, 
                    show_controls=show_controls
                )
                if show_controls:
                    if st.button("Remove Visual", key=f"del_chart_{i}"):
                        st.session_state['univ_charts'].pop(i)
                        st.rerun()
                st.divider()

    def render_interactive_chart(self, df, default_y=None, default_x=None, chart_type="bar", key_prefix="chart", lang="en", show_controls=True):
        """Helper to render a chart with optional Axis/Agg/TopN controls."""
        
        if show_controls:
            with st.container(border=True):
                # Controls Bar
                c1, c2, c3, c4, c5, c6 = st.columns([2, 2, 1.5, 1.5, 1, 1])
                
                num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
                cat_cols = df.select_dtypes(include=['object', 'category', 'datetime', 'datetimetz']).columns.tolist()
                
                # Chart Type Selection
                type_options = ["Bar", "Line", "Area", "Pie", "Scatter"]
                current_type = c1.selectbox("Type", type_options, index=type_options.index(chart_type.capitalize()) if chart_type.capitalize() in type_options else 0, key=f"{key_prefix}_type")
                
                x_col = c2.selectbox(t("x_axis_label", lang), cat_cols if current_type != "Scatter" else num_cols + cat_cols, index=cat_cols.index(default_x) if default_x in cat_cols else 0, key=f"{key_prefix}_x")
                y_col = c3.selectbox(t("y_axis_label", lang), num_cols, index=num_cols.index(default_y) if default_y in num_cols else 0, key=f"{key_prefix}_y")
                agg = c4.selectbox(t("agg_type_label", lang), ["Sum", "Average", "Count", "Distinct Count", "Min", "Max"], key=f"{key_prefix}_agg")
                limit = c5.number_input(t("rows_to_show", lang), value=10, min_value=1, max_value=100, step=1, key=f"{key_prefix}_limit")
                sort_order = c6.selectbox("Sort", ["Top", "Bottom"], key=f"{key_prefix}_sort")
                
                chart_type = current_type.lower()
        else:
            # Silent Defaults (Clean Mode)
            x_col = default_x
            y_col = default_y
            agg = "Average" if any(x in str(y_col).lower() for x in ['price', 'rate', 'avg']) else "Sum"
            limit = 10
            sort_order = "Top"
        
        # Process & Render
        try:
            if agg == "Sum": 
                tdf = df.groupby(x_col)[y_col].sum().reset_index()
            elif agg == "Average": 
                tdf = df.groupby(x_col)[y_col].mean().reset_index()
            elif agg == "Count": 
                tdf = df.groupby(x_col)[y_col].count().reset_index()
            elif agg == "Distinct Count": 
                tdf = df.groupby(x_col)[y_col].nunique().reset_index()
            elif agg == "Min": 
                tdf = df.groupby(x_col)[y_col].min().reset_index()
            elif agg == "Max": 
                tdf = df.groupby(x_col)[y_col].max().reset_index()
            
            # Sorting & Limiting
            tdf = tdf.sort_values(by=y_col, ascending=(sort_order == "Bottom")).head(limit)
            
            # Render Chart
            theme_template = "plotly_dark" if st.session_state.get('theme')=='dark' else "plotly_white"
            
            if chart_type == "line":
                fig = px.line(tdf, x=x_col, y=y_col, markers=True, template=theme_template)
                fig.update_traces(line_color='#8b5cf6')
            elif chart_type == "area" or chart_type == "trend":
                fig = px.area(tdf, x=x_col, y=y_col, template=theme_template)
                fig.update_traces(line_color='#8b5cf6', fillcolor='rgba(139, 92, 246, 0.3)')
            elif chart_type == "pie":
                fig = px.pie(tdf, names=x_col, values=y_col, hole=0.4, template=theme_template)
            elif chart_type == "scatter":
                fig = px.scatter(tdf, x=x_col, y=y_col, template=theme_template)
            else: # Bar fallback
                fig = px.bar(tdf, x=x_col, y=y_col, text_auto='.2s', template=theme_template)
                fig.update_traces(marker_color='#3b82f6')
            
            st.plotly_chart(fig, use_container_width=True, key=f"{key_prefix}_plot")
            
            # --- NEW: Smart Caption ---
            if tdf is not None and not tdf.empty:
                top_val = tdf.iloc[0]
                summary = f"**{t('insight_label', lang)}** "
                summary += f"The highest **{y_col}** is found in **{top_val[x_col]}** with a value of **{top_val[y_col]:,.2f}** ({agg}). "
                summary += f"Showing top {len(tdf)} results."
                st.info(summary)
                
        except Exception as e:
            st.error(f"Chart Error: {str(e)}")


    def _render_visuals(self, df: pd.DataFrame, visuals: list, persona: str, key_suffix: str = ""):
        """Render a list of visual specifications with editable titles."""
        if not visuals:
            st.info("No visualizations defined for this view.")
            return
        
        # Initialize custom titles storage
        if 'custom_chart_titles' not in st.session_state:
            st.session_state['custom_chart_titles'] = {}
        
        col1, col2 = st.columns(2)
        for idx, vis in enumerate(visuals):
            target_col = col1 if idx % 2 == 0 else col2
            with target_col:
                # Get title (custom or default)
                chart_key = f"{persona}_{key_suffix}_{idx}"
                default_title = vis.get("title", f"Chart {idx+1}")
                custom_title = st.session_state['custom_chart_titles'].get(chart_key, default_title)
                
                chart_type = vis.get("type", "bar").lower()
                columns = vis.get("columns", [])
                insight = vis.get("insight", "")
                
                # Editable title with popover
                title_col, edit_col = st.columns([10, 1])
                with title_col:
                    st.markdown(f"**{custom_title}**")
                with edit_col:
                    with st.popover("Edit"):
                        new_title = st.text_input("Chart Title", value=custom_title, key=f"title_edit_{chart_key}")
                        if new_title != custom_title:
                            st.session_state['custom_chart_titles'][chart_key] = new_title
                            st.rerun()
                
                if insight:
                    st.caption(insight)
                
                top_n = 20
                ascending = False
                
                if chart_type in ['bar', 'pie', 'treemap', 'line']:
                     with st.popover("Chart Controls"):
                         c1, c2 = st.columns(2)
                         with c1:
                             top_n = st.slider("Elements", 5, 50, 10, key=f"top_{persona}_{idx}_{chart_type}_{key_suffix}")
                         with c2:
                             order = st.radio("Sort", ["High to Low", "Low to High"], index=0, key=f"ord_{persona}_{idx}_{chart_type}_{key_suffix}")
                             ascending = (order == "Low to High")

                try:
                    fig = self._create_chart(df, chart_type, columns, top_n=top_n, ascending=ascending, persona=persona)
                    if fig:
                        st.plotly_chart(fig, use_container_width=True, key=f"chart_{persona}_{idx}_{chart_type}_{key_suffix}")
                    else:
                        st.warning(f"Could not create {chart_type} chart with columns: {columns}")
                except Exception as e:
                    st.error(f"Chart Error: {e}")
    
    
    def render_deep_dive(self, df: pd.DataFrame):
        """
        Renders a comprehensive 'Deep Dive' dashboard tab for the Analyst.
        """
        st.markdown("### Comprehensive Deep Dive Data Analysis")
        st.caption("Automated granular analysis of key metrics, trends, and top performers.")
        
        # 1. Dynamic KPI Wall
        st.markdown("#### Performance Metrics")
        num_cols = df.select_dtypes(include=[np.number]).columns
        kpi_candidates = [c for c in num_cols if self._is_chartable(df, c) and not c.lower().endswith("id")]
        
        if kpi_candidates:
            cols = st.columns(min(len(kpi_candidates), 4))
            for i, col in enumerate(kpi_candidates[:8]): 
                with cols[i % 4]:
                    val = df[col].sum()
                    st.metric(label=f"Total {col}", value=f"{val:,.2f}" if val > 1000 else f"{val:.2f}")
        else:
            st.info("No numeric metrics found for KPI display.")
            
        st.divider()

        # 2. Advanced Trend Analysis
        st.markdown("#### Trend Analysis")
        time_cols = df.select_dtypes(include=['datetime', 'datetimetz']).columns
        date_obj_cols = [c for c in df.columns if 'date' in c.lower() and c not in time_cols]
        all_time_candidates = list(time_cols) + date_obj_cols
        
        if all_time_candidates and kpi_candidates:
            primary_date = all_time_candidates[0]
            primary_metric = kpi_candidates[0]
            
            c1, c2 = st.columns([3, 1])
            with c1:
                try:
                    hist_df = df.groupby(primary_date)[primary_metric].sum().reset_index()
                    fig = px.area(hist_df, x=primary_date, y=primary_metric, title=f"{primary_metric} Trend Over Time", template="plotly_dark" if st.session_state.get('theme')=='dark' else "plotly_white")
                    fig.update_traces(line_color='#8b5cf6', fill_color='rgba(139, 92, 246, 0.3)')
                    st.plotly_chart(fig, use_container_width=True, key="deep_dive_trend")
                except:
                    st.warning("Could not generate trend chart.")
            
            with c2:
                st.markdown("**Seasonality View**")
                try:
                    if pd.api.types.is_datetime64_any_dtype(df[primary_date]):
                         df['Month'] = df[primary_date].dt.month_name()
                         monthly = df.groupby('Month')[primary_metric].mean().reindex(['January','February','March','April','May','June','July','August','September','October','November','December']).reset_index()
                         fig_s = px.bar(monthly, x='Month', y=primary_metric, title="Avg by Month")
                         fig_s.update_layout(xaxis=dict(tickfont=dict(size=10)), showlegend=False, margin=dict(l=0, r=0, t=30, b=0), height=300)
                         st.plotly_chart(fig_s, use_container_width=True, key="deep_dive_seasonality")
                except:
                    st.info("Seasonality analysis unavailable.")

        st.divider()

        # 3. Categorical Breakdown (Top 5) & Top Performers
        st.markdown("#### Top Performers & Category Breakdown")
        cat_cols = [c for c in df.select_dtypes(include=['object', 'category']).columns if df[c].nunique() > 1 and df[c].nunique() < 100]
        
        if cat_cols and kpi_candidates:
            target_metric = kpi_candidates[0]
            col_left, col_right = st.columns(2)
            
            with col_left:
                st.markdown(f"**Top Categories by {target_metric}**")
                active_cat = st.selectbox("Select Dimension", cat_cols, key="dd_dim_select")
                top_cats = df.groupby(active_cat)[target_metric].sum().sort_values(ascending=False).head(5).reset_index()
                fig_cat = px.bar(top_cats, y=active_cat, x=target_metric, orientation='h', title=f"Top 5 {active_cat}s", color=target_metric)
                st.plotly_chart(fig_cat, use_container_width=True, key="deep_dive_top_cats")
                
            with col_right:
                st.markdown(f"**Top Items Table**")
                item_cols = [c for c in df.select_dtypes(include=['object']).columns if df[c].nunique() > 5 and df[c].nunique() < len(df) * 0.9]
                target_item = item_cols[0] if item_cols else cat_cols[0]
                top_items = df.groupby(target_item)[kpi_candidates[:3]].sum().sort_values(target_metric, ascending=False).head(10)
                st.dataframe(top_items.style.format("{:,.0f}"), use_container_width=True)

    def render_manual_explorer(self, df: pd.DataFrame, persona: str = "Manager"):
        """Allow user to manually select columns and auto-generate chart."""
        if df is None or df.empty:
            return
            
        st.subheader("Custom Chart Explorer")
        valid_cols = [c for c in df.columns if self._is_chartable(df, c)]
        
        # Universal Chart Options for ALL personas (as requested)
        chart_options = [
            "Auto", "Bar", "Line", "Scatter", "Pie", "Box", 
            "Histogram", "Treemap", "Heatmap", "Area", 
            "Funnel", "Sunburst", "Violin", "Density Heatmap"
        ]

        cols = st.columns(3)
        with cols[0]:
            col1 = st.selectbox("Select X-Axis / Main Column", valid_cols, key="manual_col1")
        with cols[1]:
            col2 = st.selectbox("Select Y-Axis (Optional)", ["None"] + valid_cols, key="manual_col2")
        with cols[2]:
            chart_override = st.selectbox("Chart Type (Auto)", chart_options, key="manual_chart_type")
        
        # Chart Advisor suggestion (smart recommendation)
        try:
            from modules.chart_advisor import suggest_chart_type
            lang = st.session_state.get("language", "en")
            adv = suggest_chart_type(col1, None if col2 == "None" else col2, df, lang)
            reason_display = adv["reason_ar"] if lang == "ar" else adv["reason_en"]
            st.caption(f"{reason_display} | Suggested: **{adv['recommended_type']}**")
        except Exception:
            pass
            
        if st.button("Generate Chart"):
            selected_cols = [col1]
            if col2 != "None":
                selected_cols.append(col2)
            
            if chart_override == "Auto":
                try:
                    from modules.chart_advisor import suggest_chart_type
                    lang = st.session_state.get("language", "en")
                    adv = suggest_chart_type(col1, None if col2 == "None" else col2, df, lang)
                    chart_type = adv["recommended_type"]
                    reason = adv["reason_en"] if lang != "ar" else adv["reason_ar"]
                except Exception:
                    chart_type, reason = self._smart_select_chart(df, selected_cols)
                if persona != "Analyst" and chart_type in ['histogram', 'box', 'scatter']:
                    chart_type = "bar"
                    reason = "Auto-switched to Bar for simplified view."
            else:
                chart_type = chart_override.lower()
                reason = "User manually selected this chart type."
                
            st.markdown(f"**Result: {chart_type.title()} Chart**")
            st.info(f"System Logic: {reason}")
            
            fig = self._create_chart(df, chart_type, selected_cols, persona=persona)
            if fig:
                st.plotly_chart(fig, use_container_width=True, key="manual_chart_result")
            else:
                st.error("Could not generate chart with selected data.")

    def _smart_select_chart(self, df: pd.DataFrame, columns: list) -> tuple:
        """
        Intelligently pick a chart type based on column types.
        """
        if not columns:
            return "bar", "Default"
            
        c1 = columns[0]
        c1_type = "number" if pd.api.types.is_numeric_dtype(df[c1]) else "date" if pd.api.types.is_datetime64_any_dtype(df[c1]) else "cat"
        
        if len(columns) == 1:
            if c1_type == "number":
                return "histogram", "Single numeric variable -> Histogram shows distribution."
            else:
                return "bar", "Single categorical variable -> Bar chart shows counts."
                
        c2 = columns[1]
        c2_type = "number" if pd.api.types.is_numeric_dtype(df[c2]) else "date" if pd.api.types.is_datetime64_any_dtype(df[c2]) else "cat"
        
        if c1_type == "date" and c2_type == "number":
            return "line", "Time-series data (Date + Number) -> Line chart best shows trends."
        elif c1_type == "cat" and c2_type == "number":
            return "bar", "Categorical vs Numeric -> Bar chart is standard."
        elif c1_type == "number" and c2_type == "number":
            return "scatter", "Two Numeric variables -> Scatter plot shows correlation."
        elif c1_type == "cat" and c2_type == "cat":
            return "heatmap", "Two Categories -> Heatmap shows frequency/crosstab."
            
        return "bar", "Standard fallback."

    def _create_chart(self, df: pd.DataFrame, chart_type: str, columns: list, top_n: int = 20, ascending: bool = False, persona: str = "Manager"):
        """
        Create a Plotly figure with professional enhancements.
        """
        if df is None or df.empty:
            return None
        theme = st.session_state.get('theme', 'dark')
        template = "plotly_dark" if theme == 'dark' else "plotly_white"
        if not columns:
            return None
            
        MAX_POINTS = 3000
        df_plot = df.sample(n=MAX_POINTS, random_state=42) if len(df) > MAX_POINTS else df

        try:
            agg_method, agg_label = self._get_agg_label(columns[0 if chart_type != 'line' else 1], persona)
            cols_scale_dark = ["#8b5cf6", "#06b6d4"] 
            cols_scale_light = ["#6366f1", "#14b8a6"]
            current_scale = cols_scale_dark if theme == 'dark' else cols_scale_light
            fig = None
            
            if chart_type == 'bar':
                if len(columns) > 1:
                    y_col = columns[1]
                    if pd.api.types.is_numeric_dtype(df[y_col]):
                        agg_method, agg_label = self._get_agg_label(y_col, persona)
                        if agg_method == "sum":
                            agg = df.groupby(columns[0])[y_col].sum().reset_index()
                        elif agg_method == "mean":
                            agg = df.groupby(columns[0])[y_col].mean().reset_index()
                        else:
                            agg = df.groupby(columns[0])[y_col].count().reset_index()
                            agg_label = "Count"
                        agg = agg.sort_values(y_col, ascending=ascending).head(top_n)
                        fig = px.bar(agg, x=columns[0], y=y_col, title=f"<b>{agg_label} {y_col}</b> by {columns[0]}", template=template, color=y_col, color_continuous_scale=current_scale)
                else:
                    counts = df[columns[0]].value_counts(ascending=ascending).head(top_n).reset_index()
                    counts.columns = [columns[0], 'count']
                    fig = px.bar(counts, x=columns[0], y='count', title=f"<b>Count of {columns[0]}</b>", template=template, color='count', color_continuous_scale=current_scale)

            elif chart_type == 'line':
                if len(columns) > 1:
                     x_col, y_col = columns[0], columns[1]
                     df_sorted = df.sort_values(x_col)
                     fig = px.line(df_sorted, x=x_col, y=y_col, markers=True, title=f"<b>{agg_label} {y_col}</b> Trend", template=template)
                     fig.update_traces(line=dict(width=5, color='#7c3aed', shape='spline'), marker=dict(size=10, color='white', line=dict(width=3, color='#7c3aed')))

            elif chart_type == 'scatter':
                fig = px.scatter(df_plot, x=columns[0], y=columns[1] if len(columns)>1 else None, title=f"<b>Relationship</b>: {columns[1]} vs {columns[0]}" if len(columns)>1 else f"Scatter of {columns[0]}", template=template, opacity=0.8, color=columns[1] if len(columns)>1 else None, color_continuous_scale=current_scale)
            
            elif chart_type == 'pie':
                y_col = columns[1] if len(columns)>1 else None
                fig = px.pie(df_plot, names=columns[0], values=y_col, hole=0.4, title=f"<b>{agg_label} {y_col or columns[0]} Breakdown</b>", template=template)
                fig.update_traces(textposition='inside', textinfo='percent+label', marker=dict(line=dict(color='#FFFFFF', width=1)))

            elif chart_type == 'histogram':
                fig = px.histogram(df_plot, x=columns[0], title=f"<b>Distribution of {columns[0]}</b>", template=template, color_discrete_sequence=[current_scale[0]], nbins=30)
                fig.update_layout(bargap=0.1)

            elif chart_type == 'box':
                y_col = columns[1] if len(columns) > 1 else columns[0]
                x_col = columns[0] if len(columns) > 1 else None
                fig = px.box(df_plot, x=x_col, y=y_col, title=f"<b>Statistical Distribution of {y_col}</b>" + (f" by {x_col}" if x_col else ""), template=template, color=x_col if x_col else None, color_discrete_sequence=current_scale if x_col else [current_scale[0]])

            elif chart_type == 'treemap':
                fig = px.treemap(df_plot, path=[columns[0]], values=columns[1] if len(columns)>1 else None, title=f"<b>Hierarchical View of {columns[0]}</b>", template=template, color_discrete_sequence=current_scale)

            elif chart_type == 'heatmap':
                if len(columns) > 1:
                    fig = px.density_heatmap(df_plot, x=columns[0], y=columns[1], title=f"<b>Density Heatmap</b>: {columns[0]} vs {columns[1]}", template=template, color_continuous_scale=current_scale)
                else:
                    fig = px.histogram(df_plot, x=columns[0], title=f"<b>Heatmap Fallback (Hist)</b>: {columns[0]}", template=template)

            if fig:
                fig.update_layout(font_family="Inter, sans-serif", title_font_size=20, margin=dict(t=60, b=40, l=40, r=40), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', hovermode="x unified", xaxis=dict(showgrid=False, zeroline=False), yaxis=dict(showgrid=True, gridcolor='rgba(128,128,128,0.1)', zeroline=False), coloraxis_showscale=False, transition_duration=500)
                if chart_type in ['bar', 'line']:
                    fig.update_traces(marker_line_width=1.5, marker_line_color='rgba(255,255,255,0.2)')
                    if chart_type == 'bar': fig.update_traces(marker_pattern_shape="")
                return fig
        except Exception as e:
            st.warning(f"Advanced Render Failed ({chart_type})")
            return None
        return None
    
    def _render_correlation_heatmap(self, df: pd.DataFrame, persona: str):
        """Render correlation heatmap for analyst view."""
        num_cols = df.select_dtypes(include=[np.number]).columns
        if len(num_cols) < 2: return
        st.markdown("### Correlation Heatmap")
        corr_matrix = df[num_cols].corr()
        fig = px.imshow(corr_matrix, text_auto=True, aspect="auto", color_continuous_scale="RdBu_r", zmin=-1, zmax=1)
        fig.update_layout(height=500)
        st.plotly_chart(fig, use_container_width=True, key=f"heatmap_{persona}_correlation")
    
    def render_fallback_dashboard(self, df: pd.DataFrame, persona: str):
        """Render basic dashboard when blueprint unavailable."""
        st.subheader(f"{persona} Dashboard (Fallback)")
        num_cols = df.select_dtypes(include=[np.number]).columns
        if not num_cols.empty:
            st.markdown("### Quick Metrics")
            cols = st.columns(min(len(num_cols), 4))
            for i, col in enumerate(num_cols[:4]):
                with cols[i]: st.metric(f"Sum of {col}", f"{df[col].sum():,.2f}")
        st.divider()
        if persona == "Manager":
            cat_cols = df.select_dtypes(include=['object']).columns
            if not cat_cols.empty and not num_cols.empty:
                fig = px.bar(df.head(20), x=cat_cols[0], y=num_cols[0], title="Top Categories")
                st.plotly_chart(fig, use_container_width=True, key="fallback_manager_bar")
        elif persona == "Analyst":
            if len(num_cols) > 1:
                fig = px.imshow(df[num_cols].corr(), text_auto=True, title="Correlation Matrix")
                st.plotly_chart(fig, use_container_width=True, key="fallback_analyst_heatmap")
        elif persona == "Employee":
            if not num_cols.empty:
                fig = px.histogram(df, x=num_cols[0], title=f"Distribution of {num_cols[0]}")
                st.plotly_chart(fig, use_container_width=True, key="fallback_employee_hist")
    
    def render_interactive_dashboard(self, df: pd.DataFrame, ai_blueprint: dict, persona: str = "Manager"):
        """Interactive dashboard with global filters."""
        st.subheader(f"Interactive Executive Dashboard ({persona})")
        st.markdown("### Global Filters")
        with st.container(border=True):
            flt_col1, flt_col2 = st.columns(2)
            filtered_df = df.copy()
            date_cols = df.select_dtypes(include=['datetime', 'datetimetz']).columns
            if not date_cols.empty:
                primary_date = date_cols[0]
                min_date, max_date = df[primary_date].min(), df[primary_date].max()
                with flt_col1:
                     date_range = st.date_input("Select Date Range", value=(min_date, max_date), min_value=min_date, max_value=max_date, key="dash_date_filter")
                     if len(date_range) == 2:
                         start_d, end_d = date_range
                         mask = (filtered_df[primary_date].dt.date >= start_d) & (filtered_df[primary_date].dt.date <= end_d)
                         filtered_df = filtered_df[mask]
            cat_cols = [c for c in df.select_dtypes(include=['object', 'category']).columns if df[c].nunique() < 50 and df[c].nunique() > 1 and self._is_chartable(df, c)]
            if cat_cols:
                target_cat = cat_cols[0]
                with flt_col2:
                    selected_cats = st.multiselect(f"Filter by {target_cat}", options=df[target_cat].unique(), default=df[target_cat].unique(), key="dash_cat_filter")
                    if selected_cats: filtered_df = filtered_df[filtered_df[target_cat].isin(selected_cats)]
        st.divider()
        if filtered_df.empty:
            st.warning("No data matches the selected filters.")
            return
        view_key_map = {"Manager": "manager_view", "Analyst": "analyst_view", "Employee": "employee_view"}
        view_key = view_key_map.get(persona, "manager_view")
        layout = ai_blueprint.get("dashboard_layout", {})
        view_data = layout.get(view_key, ai_blueprint.get(view_key, {}))
        kpis = view_data.get("kpis", ai_blueprint.get("kpis", []))
        if kpis:
            st.markdown("### Live KPIs")
            kpi_cols = st.columns(min(len(kpis), 4))
            for idx, kpi in enumerate(kpis[:4]):
                with kpi_cols[idx]:
                    name = kpi.get("name", f"KPI {idx+1}")
                    formula = kpi.get("dna", kpi.get("formula", "N/A"))
                    value = self._try_calculate_kpi(filtered_df, formula)
                    st.metric(name, value)
        st.divider()
        visuals = view_data.get("visuals", []) or self._generate_auto_insights(filtered_df, persona)
        self._render_visuals(filtered_df, visuals, persona, key_suffix="interactive")

    def run_role_based_dashboard(self, df, role): self.render_fallback_dashboard(df, role)
    def run_dynamic_dashboard(self, df, bp, role="Manager"): self.render_persona_dashboard(df, bp, role)
