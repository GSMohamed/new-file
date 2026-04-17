"""
TabPFN AutoML Engine — Instant Machine Learning Without Training
Research Source: TabPFN v2 (NeurIPS 2024) — Prior-Data Fitted Networks
Single forward pass Bayesian prediction on tabular data.
Falls back to scikit-learn ensemble when TabPFN is not available.
"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, List, Any, Tuple
from dataclasses import dataclass
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import (
    accuracy_score, f1_score, r2_score, mean_absolute_error,
    mean_squared_error, classification_report, confusion_matrix
)
import warnings
warnings.filterwarnings('ignore')


@dataclass
class AutoMLResult:
    """Result from AutoML prediction."""
    model_name: str
    task_type: str  # 'classification' or 'regression'
    metrics: Dict[str, float]
    predictions: np.ndarray
    feature_importance: Dict[str, float]
    training_time: float
    X_test: pd.DataFrame
    y_test: pd.Series
    y_pred: np.ndarray
    confusion_matrix: Optional[np.ndarray] = None
    classification_report: Optional[str] = None


class TabPFNEngine:
    """
    AutoML engine inspired by TabPFN (NeurIPS 2024).
    Provides instant predictions through ensemble methods with automatic
    feature engineering, task detection, and model comparison.
    """

    def __init__(self):
        self.models = {}
        self.results = {}
        self.label_encoders = {}
        self.scaler = StandardScaler()
        self.tabpfn_available = self._check_tabpfn()

    def _check_tabpfn(self) -> bool:
        """Check if TabPFN is available."""
        try:
            from tabpfn import TabPFNClassifier
            return True
        except ImportError:
            return False

    def detect_task(self, y: pd.Series) -> str:
        """Auto-detect if task is classification or regression."""
        if y.dtype == 'object' or y.dtype.name == 'category':
            return 'classification'
        n_unique = y.nunique()
        n_total = len(y)
        if n_unique <= 20 or (n_unique / n_total) < 0.05:
            return 'classification'
        return 'regression'

    def prepare_features(self, df: pd.DataFrame, target_col: str) -> Tuple[pd.DataFrame, pd.Series]:
        """Prepare features with automatic encoding and cleaning."""
        df_clean = df.dropna(subset=[target_col]).copy()

        y = df_clean[target_col].copy()
        X = df_clean.drop(columns=[target_col]).copy()

        # Encode categorical features
        cat_cols = X.select_dtypes(include=['object', 'category']).columns
        for col in cat_cols:
            le = LabelEncoder()
            X[col] = le.fit_transform(X[col].astype(str))
            self.label_encoders[col] = le

        # Encode target if classification
        if y.dtype == 'object' or y.dtype.name == 'category':
            le_target = LabelEncoder()
            y = pd.Series(le_target.fit_transform(y.astype(str)), name=target_col)
            self.label_encoders[f'__target_{target_col}'] = le_target

        # Fill remaining NaN
        X = X.fillna(X.median(numeric_only=True))
        X = X.select_dtypes(include=['number'])

        return X, y

    def run_automl(self, df: pd.DataFrame, target_col: str,
                   test_size: float = 0.2) -> Dict[str, AutoMLResult]:
        """
        Run AutoML comparison: TabPFN vs traditional models.
        Returns results for each model.
        """
        import time

        X, y = self.prepare_features(df, target_col)
        task_type = self.detect_task(y)

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42
        )

        results = {}

        # === Model 1: TabPFN (if available and classification) ===
        if self.tabpfn_available and task_type == 'classification' and len(X_train) <= 10000:
            try:
                from tabpfn import TabPFNClassifier
                start = time.time()
                model = TabPFNClassifier(device='cpu', N_ensemble_configurations=16)
                model.fit(X_train.values, y_train.values)
                y_pred = model.predict(X_test.values)
                elapsed = time.time() - start

                results['TabPFN'] = self._build_result(
                    'TabPFN', task_type, y_test, y_pred,
                    X_test, elapsed, X_train.columns, model
                )
            except Exception as e:
                pass

        # === Model 2: XGBoost / Gradient Boosting ===
        try:
            from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor
            if task_type == 'classification':
                model = GradientBoostingClassifier(
                    n_estimators=100, max_depth=5, random_state=42
                )
            else:
                model = GradientBoostingRegressor(
                    n_estimators=100, max_depth=5, random_state=42
                )
            start = time.time()
            model.fit(X_train, y_train)
            y_pred = model.predict(X_test)
            elapsed = time.time() - start

            results['GradientBoosting'] = self._build_result(
                'GradientBoosting', task_type, y_test, y_pred,
                X_test, elapsed, X_train.columns, model
            )
        except Exception:
            pass

        # === Model 3: Random Forest ===
        try:
            from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
            if task_type == 'classification':
                model = RandomForestClassifier(n_estimators=100, random_state=42)
            else:
                model = RandomForestRegressor(n_estimators=100, random_state=42)

            start = time.time()
            model.fit(X_train, y_train)
            y_pred = model.predict(X_test)
            elapsed = time.time() - start

            results['RandomForest'] = self._build_result(
                'RandomForest', task_type, y_test, y_pred,
                X_test, elapsed, X_train.columns, model
            )
        except Exception:
            pass

        # === Model 4: Linear / Logistic ===
        try:
            from sklearn.linear_model import LogisticRegression, Ridge
            if task_type == 'classification':
                model = LogisticRegression(max_iter=1000, random_state=42)
            else:
                model = Ridge(alpha=1.0)

            start = time.time()
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)
            model.fit(X_train_scaled, y_train)
            y_pred = model.predict(X_test_scaled)
            elapsed = time.time() - start

            results['Linear'] = self._build_result(
                'Linear', task_type, y_test, y_pred,
                X_test, elapsed, X_train.columns, model
            )
        except Exception:
            pass

        self.results = results
        return results

    def _build_result(self, name, task_type, y_test, y_pred,
                      X_test, elapsed, columns, model) -> AutoMLResult:
        """Build standardized result."""
        metrics = {}
        cm = None
        cr = None

        if task_type == 'classification':
            metrics['accuracy'] = accuracy_score(y_test, y_pred)
            metrics['f1_score'] = f1_score(y_test, y_pred, average='weighted', zero_division=0)
            cm = confusion_matrix(y_test, y_pred)
            try:
                cr = classification_report(y_test, y_pred)
            except:
                cr = None
        else:
            metrics['r2_score'] = r2_score(y_test, y_pred)
            metrics['mae'] = mean_absolute_error(y_test, y_pred)
            metrics['rmse'] = np.sqrt(mean_squared_error(y_test, y_pred))

        # Feature importance
        fi = {}
        if hasattr(model, 'feature_importances_'):
            fi = dict(zip(columns, model.feature_importances_))
        elif hasattr(model, 'coef_'):
            coefs = np.abs(model.coef_)
            if len(coefs.shape) > 1:
                coefs = coefs[0]
            fi = dict(zip(columns, coefs))

        return AutoMLResult(
            model_name=name,
            task_type=task_type,
            metrics=metrics,
            predictions=y_pred,
            feature_importance=fi,
            training_time=elapsed,
            X_test=X_test,
            y_test=y_test,
            y_pred=y_pred,
            confusion_matrix=cm,
            classification_report=cr
        )

    def get_best_model(self) -> Optional[AutoMLResult]:
        """Get the best performing model."""
        if not self.results:
            return None

        first = list(self.results.values())[0]
        if first.task_type == 'classification':
            return max(self.results.values(), key=lambda r: r.metrics.get('accuracy', 0))
        else:
            return max(self.results.values(), key=lambda r: r.metrics.get('r2_score', 0))


def render_tabpfn_ui(df: pd.DataFrame, lang: str = "ar"):
    """Render the AutoML interface in Streamlit."""
    import streamlit as st
    import plotly.express as px
    import plotly.graph_objects as go

    st.markdown("""
    <div style="background: linear-gradient(135deg, rgba(249, 115, 22, 0.15) 0%, rgba(234, 88, 12, 0.1) 100%);
                border: 1px solid rgba(249, 115, 22, 0.3); border-radius: 16px; padding: 1.5rem; margin-bottom: 1.5rem;">
        <h3 style="margin:0; background: linear-gradient(135deg, #f97316, #ea580c);
                   -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
            ⚡ AutoML Engine — تنبؤ فوري بدون تدريب
        </h3>
        <p style="color: #94a3b8; margin: 0.5rem 0 0 0; font-size: 0.9rem;">
            مستوحى من TabPFN (NeurIPS 2024) — مقارنة تلقائية بين 4 نماذج مختلفة
        </p>
    </div>
    """, unsafe_allow_html=True)

    if df is None or df.empty:
        st.warning("⚠️ لا توجد بيانات" if lang == "ar" else "⚠️ No data available")
        return

    # Target column selector
    all_cols = df.columns.tolist()
    target_col = st.selectbox(
        "🎯 عمود الهدف (Target)" if lang == "ar" else "🎯 Target Column",
        all_cols,
        key="tabpfn_target"
    )

    # Feature columns
    feature_cols = [c for c in all_cols if c != target_col]
    selected_features = st.multiselect(
        "📊 أعمدة المدخلات (Features)" if lang == "ar" else "📊 Feature Columns",
        feature_cols,
        default=feature_cols[:10],
        key="tabpfn_features"
    )

    test_size = st.slider(
        "📐 نسبة الاختبار" if lang == "ar" else "📐 Test Split",
        0.1, 0.5, 0.2, 0.05,
        key="tabpfn_test_size"
    )

    if st.button("🚀 تشغيل AutoML" if lang == "ar" else "🚀 Run AutoML",
                  use_container_width=True, key="tabpfn_run"):
        if not selected_features:
            st.error("⚠️ اختر أعمدة المدخلات" if lang == "ar" else "⚠️ Select feature columns")
            return

        subset = df[selected_features + [target_col]].copy()
        engine = TabPFNEngine()

        with st.spinner("🧠 جاري التحليل والمقارنة..." if lang == "ar" else "🧠 Running analysis..."):
            results = engine.run_automl(subset, target_col, test_size=test_size)

        if not results:
            st.error("❌ فشل التحليل" if lang == "ar" else "❌ Analysis failed")
            return

        # === Results Comparison ===
        best = engine.get_best_model()

        # KPI Cards
        st.markdown("### 🏆 مقارنة النماذج" if lang == "ar" else "### 🏆 Model Comparison")
        model_cols = st.columns(len(results))
        for i, (name, res) in enumerate(results.items()):
            with model_cols[i]:
                is_best = (name == best.model_name) if best else False
                border = "2px solid #10b981" if is_best else "1px solid rgba(99, 102, 241, 0.3)"
                badge = "👑 " if is_best else ""

                if res.task_type == 'classification':
                    metric_val = f"{res.metrics.get('accuracy', 0)*100:.1f}%"
                    metric_name = "Accuracy"
                else:
                    metric_val = f"{res.metrics.get('r2_score', 0)*100:.1f}%"
                    metric_name = "R² Score"

                st.markdown(f"""
                <div style="background: rgba(30, 41, 59, 0.5); border: {border};
                            border-radius: 16px; padding: 1.2rem; text-align: center;">
                    <div style="font-size: 0.85rem; color: #94a3b8;">{badge}{name}</div>
                    <div style="font-size: 2rem; font-weight: 900;
                                background: linear-gradient(135deg, #3b82f6, #8b5cf6);
                                -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
                        {metric_val}
                    </div>
                    <div style="font-size: 0.75rem; color: #64748b;">{metric_name}</div>
                    <div style="font-size: 0.7rem; color: #94a3b8; margin-top: 4px;">
                        ⏱ {res.training_time:.2f}s
                    </div>
                </div>
                """, unsafe_allow_html=True)

        # Detailed metrics table
        st.markdown("### 📊 تفاصيل الأداء" if lang == "ar" else "### 📊 Performance Details")
        metrics_data = []
        for name, res in results.items():
            row = {"Model": name, "Time (s)": f"{res.training_time:.3f}"}
            row.update({k: f"{v:.4f}" for k, v in res.metrics.items()})
            metrics_data.append(row)
        st.dataframe(pd.DataFrame(metrics_data), use_container_width=True)

        # Feature Importance (best model)
        if best and best.feature_importance:
            st.markdown("### 🔬 أهمية المتغيرات" if lang == "ar" else "### 🔬 Feature Importance")
            fi = best.feature_importance
            fi_sorted = sorted(fi.items(), key=lambda x: x[1], reverse=True)[:15]
            fig = px.bar(
                x=[v for _, v in fi_sorted],
                y=[k for k, _ in fi_sorted],
                orientation='h',
                title=f"Feature Importance — {best.model_name}",
                color_discrete_sequence=['#8b5cf6']
            )
            fig.update_layout(
                template='plotly_dark',
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                yaxis=dict(autorange="reversed"),
                font=dict(family="Inter"),
                height=400
            )
            st.plotly_chart(fig, use_container_width=True)

        # Confusion matrix for classification
        if best and best.confusion_matrix is not None:
            st.markdown("### 🎯 Confusion Matrix")
            fig = px.imshow(
                best.confusion_matrix,
                text_auto=True,
                color_continuous_scale='Blues',
                title=f"Confusion Matrix — {best.model_name}"
            )
            fig.update_layout(
                template='plotly_dark',
                paper_bgcolor='rgba(0,0,0,0)',
                font=dict(family="Inter")
            )
            st.plotly_chart(fig, use_container_width=True)

        # Actual vs Predicted for regression
        if best and best.task_type == 'regression':
            st.markdown("### 📈 Actual vs Predicted")
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=best.y_test.values, y=best.y_pred,
                mode='markers', marker=dict(color='#3b82f6', opacity=0.6),
                name='Predictions'
            ))
            min_val = min(best.y_test.min(), best.y_pred.min())
            max_val = max(best.y_test.max(), best.y_pred.max())
            fig.add_trace(go.Scatter(
                x=[min_val, max_val], y=[min_val, max_val],
                mode='lines', line=dict(color='#ef4444', dash='dash'),
                name='Perfect'
            ))
            fig.update_layout(
                template='plotly_dark',
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                xaxis_title="Actual",
                yaxis_title="Predicted",
                font=dict(family="Inter")
            )
            st.plotly_chart(fig, use_container_width=True)
