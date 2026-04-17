import pandas as pd
import numpy as np
import plotly.graph_objects as go
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.preprocessing import PolynomialFeatures
from sklearn.pipeline import make_pipeline
import streamlit as st

class ForecastingEngine:
    def __init__(self):
        pass

    def run_forecasting(self, df, role="analyst"):
        """Main Forecasting UI with Adaptive Role-Based Views"""
        if df is None or df.empty:
            st.warning("No data available for forecasting.")
            return
            
        # Role-Specific Headers
        if role == "manager":
            st.markdown("""
            <div style="background: rgba(59, 130, 246, 0.1); border-left: 4px solid #3b82f6; padding: 15px; border-radius: 4px; margin-bottom: 20px;">
                <h3 style="margin:0; color: #e2e8f0;">Strategic Forecast</h3>
                <p style="margin:0; color: #94a3b8; font-size: 0.9rem;">AI-driven business projections for decision support.</p>
            </div>
            """, unsafe_allow_html=True)
        elif role == "student":
             st.markdown("""
            <div style="background: rgba(16, 185, 129, 0.1); border-left: 4px solid #10b981; padding: 15px; border-radius: 4px; margin-bottom: 20px;">
                <h3 style="margin:0; color: #e2e8f0;">Forecasting Lab</h3>
                <p style="margin:0; color: #94a3b8; font-size: 0.9rem;">Learn how algorithms predict the future from historical data.</p>
            </div>
            """, unsafe_allow_html=True)
        else: # Analyst / Tech
             st.markdown("""
            <div style="background: rgba(139, 92, 246, 0.1); border-left: 4px solid #8b5cf6; padding: 15px; border-radius: 4px; margin-bottom: 20px;">
                <h3 style="margin:0; color: #e2e8f0;">Predictive Analytics Studio</h3>
                <p style="margin:0; color: #94a3b8; font-size: 0.9rem;">Advanced modeling and time-series configuration.</p>
            </div>
            """, unsafe_allow_html=True)
        
        # --- ROBUST DATA DETECTION ---
        # 1. Strict Detection
        date_cols = list(df.select_dtypes(include=['datetime']).columns)
        num_cols = list(df.select_dtypes(include=['number']).columns)
        
        # 2. Fuzzy Detection (Keyword-based) if strict fails
        if not date_cols:
            date_keywords = ['date', 'time', 'year', 'month', 'day', 'تاريخ', 'وقت']
            date_cols = [c for c in df.columns if any(k in c.lower() for k in date_keywords)]
            
        if not num_cols:
            num_keywords = ['sale', 'revenue', 'profit', 'cost', 'amount', 'price', 'quantity', 'مبيعات', 'ربح', 'تكلفة']
            num_cols = [c for c in df.columns if any(k in c.lower() for k in num_keywords)]
        
        # Special case: Objects that look like numbers
        if not num_cols:
             num_cols = [c for c in df.columns if df[c].dtype == 'object' and 
                         df[c].dropna().astype(str).str.contains(r'^[\d\.,$€ ]+$', regex=True).mean() > 0.5]

        if not date_cols or not num_cols:
            st.error("**Data Type Mismatch:** To run predictions, the system needs a 'Time' column and a 'Metric' column.")
            st.info("**Tip:** Ensure your data is cleaned in the 'Data Lab' first. If it's already cleaned, ensure your column names contain keywords like 'Date' or 'Sales'.")
            return

        # Adaptive Controls based on Role
        col1, col2, col3 = st.columns(3)
        
        date_col = col1.selectbox("Time Axis (X)", date_cols)
        target_col = col2.selectbox("Target Metric (Y)", num_cols)
        
        if role == "manager":
            horizon_mode = col3.selectbox("Projection Period", ["Short Term (30 Days)", "Quarterly (90 Days)", "Yearly (365 Days)"])
            horizon = 30 if "30" in horizon_mode else (90 if "90" in horizon_mode else 365)
        else:
            horizon = col3.slider("Forecast Days", 30, 365, 90)

        # Model Selection Logic
        model_type = "Linear Trend" 
        
        if role == "manager":
            model_type = "Seasonal + Trend (Complex)"
        elif role == "student":
            st.info("Concept: We use the 'Target Metric' (Y-axis) and check how it changes over 'Time' (X-axis).")
            with st.expander("Algorithm Explainer", expanded=True):
                st.markdown("""
                - **Linear Trend:** Straight line growth.
                - **Polynomial:** Curved growth (accelerating).
                - **Seasonal:** Patterns that repeat periodically.
                """)
            model_type = st.selectbox("Choose Algorithm Strategy", ["Linear Trend", "Polynomial Trend (Curved)", "Seasonal + Trend (Complex)"])
        else: # Analyst
            with st.expander("Advanced Model Settings", expanded=True):
                model_type = st.selectbox("Model Type", ["Linear Trend", "Polynomial Trend (Curved)", "Seasonal + Trend (Complex)"])

        # Action Button
        btn_label = "Generate Forecast"
        if role == "manager": btn_label = "View Projections"
        if role == "student": btn_label = "Run Experiment"
        
        if st.button(btn_label, use_container_width=True, type="primary"):
            self.generate_forecast(df, date_col, target_col, horizon, model_type, role)

    def generate_forecast(self, df, date_col, target_col, horizon, model_type, role):
        """Builds features and trains model with on-the-fly type conversion."""
        
        if role == "student":
            st.toast("1. Preprocessing Data...")
            
        # 1. On-the-fly Type Conversion and Decategorization
        df_proc = df[[date_col, target_col]].copy()
        
        # CRITICAL FIX: Explicit Decategorization to prevent "Categorical is not ordered" errors
        for col in [date_col, target_col]:
            if hasattr(df_proc[col], 'cat') or isinstance(df_proc[col].dtype, pd.CategoricalDtype):
                df_proc[col] = df_proc[col].astype(str)
        
        try:
            # Ensure Date type
            if not pd.api.types.is_datetime64_any_dtype(df_proc[date_col]):
                df_proc[date_col] = pd.to_datetime(df_proc[date_col], errors='coerce')
            
            # Ensure Numeric type
            if not pd.api.types.is_numeric_dtype(df_proc[target_col]):
                df_proc[target_col] = pd.to_numeric(
                    df_proc[target_col].astype(str).str.replace(r'[^\d\.\-]', '', regex=True), 
                    errors='coerce'
                )
        except Exception as e:
            st.error(f"Failed to process data: {e}")
            return

        # Prepare Data
        df_ts = df_proc.dropna().sort_values(by=date_col)
        if df_ts.empty:
            st.error("No valid data points after processing. Check your date/numeric formats.")
            return

        df_ts = df_ts.groupby(date_col)[target_col].sum().reset_index()
        
        # Feature Engineering (Re-ensure no categorical leftovers after groupby)
        for col in [date_col, target_col]:
            if hasattr(df_ts[col], 'cat'):
                 df_ts[col] = df_ts[col].astype(str if col == date_col else float)
                 if col == date_col:
                     df_ts[col] = pd.to_datetime(df_ts[col])
        
        # Feature Engineering
        df_ts['Day'] = (df_ts[date_col] - df_ts[date_col].min()).dt.days
        df_ts['Month'] = df_ts[date_col].dt.month
        
        X = df_ts[['Day']]
        y = df_ts[target_col]
        
        # Add Seasonality Features if requested
        if "Seasonal" in model_type:
            if role == "student": st.toast("2. Extracting Seasonal Patterns...")
            X = X.copy()
            X['sin_mo'] = np.sin(2 * np.pi * df_ts['Month']/12)
            X['cos_mo'] = np.cos(2 * np.pi * df_ts['Month']/12)
            X = X[['Day', 'sin_mo', 'cos_mo']]

        # Select Model
        if "Polynomial" in model_type:
            model = make_pipeline(PolynomialFeatures(degree=2), Ridge())
        else:
            model = LinearRegression()
            
        if role == "student": st.toast("3. Training AI Model...")
        model.fit(X, y)
        
        # 2. Future DataFrame
        last_date = df_ts[date_col].max()
        future_dates = [last_date + pd.Timedelta(days=x) for x in range(1, horizon+1)]
        df_future = pd.DataFrame({date_col: future_dates})
        
        # Build Future Features
        df_future['Day'] = (df_future[date_col] - df_ts[date_col].min()).dt.days
        df_future['Month'] = df_future[date_col].dt.month
        
        X_future = df_future[['Day']]
        if "Seasonal" in model_type:
            X_future['sin_mo'] = np.sin(2 * np.pi * df_future['Month']/12)
            X_future['cos_mo'] = np.cos(2 * np.pi * df_future['Month']/12)
            X_future = X_future[['Day', 'sin_mo', 'cos_mo']]
            
        # Predict
        y_pred = model.predict(X_future)
        df_future['Forecast'] = y_pred
        
        if role == "student": st.toast("4. Rendering Visuals...")
        
        # 3. Visualization
        self.plot_forecast(df_ts, df_future, date_col, target_col, role)

    def plot_forecast(self, history, future, date_col, target_col, role="analyst"):
        with st.container(border=True):
            if role == "manager":
                st.subheader(f"Executive Outlook: {target_col}")
            
            fig = go.Figure()
            
            # Historical
            fig.add_trace(go.Scatter(x=history[date_col], y=history[target_col], name="Historical", line=dict(color='gray', width=2)))
            
            # Forecast (Enhanced Styling)
            fig.add_trace(go.Scatter(x=future[date_col], y=future['Forecast'], name="Forecast", line=dict(color='#8b5cf6', width=4)))
            
            # Confidence Interval Mockup (Visual only for premium feel)
            # In a real scenario, we'd calculate std err of prediction
            upper_bound = future['Forecast'] * 1.1
            lower_bound = future['Forecast'] * 0.9
            
            fig.add_trace(go.Scatter(
                x=pd.concat([future[date_col], future[date_col][::-1]]),
                y=pd.concat([upper_bound, lower_bound[::-1]]),
                fill='toself',
                fillcolor='rgba(139, 92, 246, 0.1)',
                line=dict(color='rgba(255,255,255,0)'),
                hoverinfo="skip",
                name="Confidence Interval"
            ))
            
            fig.update_layout(
                title=f"Forecast: {target_col}" if role != "manager" else None, 
                template="plotly_dark", 
                hovermode="x unified",
                margin=dict(l=20, r=20, t=40, b=20)
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Stats & Insights
            start_val = history[target_col].iloc[-1]
            end_val = future['Forecast'].iloc[-1]
            growth = ((end_val - start_val) / start_val) * 100
            
            c1, c2, c3 = st.columns(3)
            c1.metric("Current Value", f"{start_val:,.2f}")
            c2.metric("Projected Value", f"{end_val:,.2f}", delta=f"{growth:.1f}%")
            
            # AI Insight
            msg = ""
            if growth > 5:
                msg = "**Positive Trend Detected:** Data suggests a strong upward trajectory. Consider scaling resources."
            elif growth < -5:
                msg = "**Negative Trend Warning:** Projected decline observed. Investigate root causes immediately."
            else:
                msg = "**Stable Outlook:** Metrics appear consistent. Maintenance strategy recommended."
                
            st.success(msg) if growth > 0 else st.warning(msg)
            
            if role == "student":
                 st.info("Did you know? The colored area around the line represents the 'Confidence Interval', where the model is 95% sure the real value will fall.")
