import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np

class AdvancedEDA:
    def __init__(self):
        pass

    def run_complete_eda(self, df):
        """Main entry point for the EDA module."""
        if df is None or df.empty:
            st.warning("No data available for EDA.")
            return
            
        st.subheader("Auto-Generated Exploratory Analysis")
        
        tab1, tab2, tab3 = st.tabs(["Univariate Analysis", "Multivariate Analysis", "Data Health Report"])
        
        with tab1:
            self.univariate_analysis(df)
            
        with tab2:
            self.multivariate_analysis(df)
            
        with tab3:
            self.data_health_report(df)
    
    def _is_valid_col(self, df, col):
        """Strict filter for ID/Serial/Unique columns."""
        col_lower = col.lower()
        forbidden_terms = ['id', 'order', 'uuid', 'serial', 'card']
        
        # 1. Name Blacklist
        if any(term in col_lower for term in forbidden_terms):
            return False
            
        # 2. Unique Identifier Check (String only)
        if df[col].dtype == 'object':
            if df[col].unique().shape[0] == df.shape[0]:
                return False
        return True

    def univariate_analysis(self, df):
        st.markdown("### Distribution of Variables")
        
        # Filter valid columns
        valid_cols = [c for c in df.columns if self._is_valid_col(df, c)]
        
        # Numerical Columns
        num_cols = [c for c in df.select_dtypes(include=[np.number]).columns if c in valid_cols]
        
        if num_cols:
            col_sel = st.selectbox("Select Numerical Column", num_cols)
            
            c1, c2 = st.columns(2)
            with c1:
                fig_hist = px.histogram(df, x=col_sel, marginal="box", title=f"Distribution of {col_sel}")
                st.plotly_chart(fig_hist, use_container_width=True)
            with c2:
                # QQ Plot or simple stats
                st.write(f"**Statistics for {col_sel}**")
                st.write(df[col_sel].describe())

        # Categorical Columns
        cat_cols = [c for c in df.select_dtypes(include=['object', 'category']).columns if c in valid_cols]
        
        if cat_cols:
            st.divider()
            cat_sel = st.selectbox("Select Categorical Column", cat_cols)
            # Fix: Explicitly name columns to avoid ambiguity with 'index' or 'count'
            counts_df = df[cat_sel].value_counts().reset_index()
            counts_df.columns = ['Category', 'Count']
            
            fig_bar = px.bar(counts_df, x='Category', y='Count', title=f"Counts of {cat_sel}")
            st.plotly_chart(fig_bar, use_container_width=True)

    def multivariate_analysis(self, df):
        st.markdown("### Relationships & Correlations")
        
        # Filter valid columns
        valid_cols = [c for c in df.columns if self._is_valid_col(df, c)]
        num_cols = [c for c in df.select_dtypes(include=[np.number]).columns if c in valid_cols]
        
        if len(num_cols) > 1:
            # Correlation Heatmap
            corr = df[num_cols].corr()
            fig_corr = px.imshow(corr, text_auto=True, color_continuous_scale='RdBu_r', title="Correlation Heatmap")
            st.plotly_chart(fig_corr, use_container_width=True)
            
            # Scatter Matrix
            st.divider()
            st.write("#### Scatter Analysis & Clustering")
            
            # K-Means Clustering Option
            use_clustering = st.checkbox("Apply K-Means Clustering to Scatter Plot")
            
            x_axis = st.selectbox("X Axis", num_cols, index=0)
            y_axis = st.selectbox("Y Axis", num_cols, index=1 if len(num_cols) > 1 else 0)
            
            color_col = None
            if use_clustering:
                from sklearn.cluster import KMeans
                
                k = st.slider("Number of Clusters (k)", 2, 8, 3)
                kmeans = KMeans(n_clusters=k, random_state=42)
                
                # Fit on X and Y only for visualization, or all num_cols?
                # Usually fit on all num_cols is better for "multivariate"
                df_cluster = df[num_cols].dropna()
                clusters = kmeans.fit_predict(df_cluster)
                
                # Re-align with original DF (roughly)
                # For safety, just plotting the points involved
                df_plot = df_cluster.copy()
                df_plot['Cluster'] = clusters.astype(str)
                color_col = 'Cluster'
                
                fig_scatter = px.scatter(df_plot, x=x_axis, y=y_axis, color='Cluster', title=f"K-Means Clustering (k={k})")
            else:
                # Filter color choices too
                color_opts = [None] + [c for c in df.columns if c in valid_cols]
                color_col = st.selectbox("Color By (Optional)", color_opts)
                fig_scatter = px.scatter(df, x=x_axis, y=y_axis, color=color_col, title=f"{x_axis} vs {y_axis}")
            
            st.plotly_chart(fig_scatter, use_container_width=True)
        else:
            st.info("Not enough valid numerical columns for correlation analysis.")

    def data_health_report(self, df):
        st.markdown("### Automated Data Health Insights")
        
        # Simple logical checks
        duplicates = df.duplicated().sum()
        missing = df.isnull().sum().sum()
        total_cells = df.size
        
        c1, c2, c3 = st.columns(3)
        c1.metric("Duplicate Rows", duplicates)
        c2.metric("Missing Cells", missing)
        c3.metric("Completeness", f"{(1 - missing/total_cells)*100:.2f}%")
        
        st.write("#### Generated Insights")
        # Generate some automated text insights
        if duplicates > 0:
            st.warning(f"⚠️ Dataset contains {duplicates} duplicate rows which might skew analysis.")
        else:
            st.success("✅ No duplicates found.")
            
        # Skewness check
        # Filter stats too?
        valid_cols = [c for c in df.columns if self._is_valid_col(df, c)]
        num_cols = [c for c in df.select_dtypes(include=[np.number]).columns if c in valid_cols]
        
        for col in num_cols:
            skew = df[col].skew()
            if abs(skew) > 1:
                st.info(f"ℹ️ Column **{col}** is highly skewed (skewness: {skew:.2f}). Consider log transformation.")
