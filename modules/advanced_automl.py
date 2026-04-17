"""
Advanced AutoML Module
Multi-algorithm model comparison with hyperparameter tuning.
Inspired by FLAML / AutoGluon / Auto-sklearn 2.0.
"""

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple, Any
import time
import streamlit as st

try:
    from sklearn.model_selection import cross_val_score, train_test_split
    from sklearn.preprocessing import LabelEncoder, StandardScaler
    from sklearn.linear_model import LogisticRegression, Ridge, Lasso, ElasticNet
    from sklearn.ensemble import (RandomForestClassifier, RandomForestRegressor,
                                  GradientBoostingClassifier, GradientBoostingRegressor,
                                  AdaBoostClassifier, AdaBoostRegressor,
                                  ExtraTreesClassifier, ExtraTreesRegressor)
    from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
    from sklearn.svm import SVC, SVR
    from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
    from sklearn.naive_bayes import GaussianNB
    from sklearn.metrics import (accuracy_score, f1_score, r2_score,
                                  mean_squared_error, mean_absolute_error,
                                  precision_score, recall_score, roc_auc_score,
                                  classification_report, confusion_matrix)
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False


@dataclass
class ModelResult:
    """Result from training a single model."""
    name: str
    model_type: str
    task: str  # classification or regression
    train_time: float
    cv_score_mean: float
    cv_score_std: float
    test_metrics: Dict[str, float]
    feature_importance: Optional[Dict[str, float]] = None
    params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AutoMLReport:
    """Full AutoML comparison report."""
    task: str
    target_column: str
    n_models: int
    results: List[ModelResult]
    best_model: ModelResult
    feature_columns: List[str]
    data_summary: Dict[str, Any]


class AdvancedAutoMLEngine:
    """Multi-algorithm AutoML engine with built-in model comparison."""

    CLASSIFIERS = {
        "Logistic Regression": (LogisticRegression, {"max_iter": 1000, "random_state": 42}),
        "Random Forest": (RandomForestClassifier, {"n_estimators": 100, "random_state": 42, "n_jobs": -1}),
        "Gradient Boosting": (GradientBoostingClassifier, {"n_estimators": 100, "random_state": 42}),
        "Extra Trees": (ExtraTreesClassifier, {"n_estimators": 100, "random_state": 42, "n_jobs": -1}),
        "Decision Tree": (DecisionTreeClassifier, {"random_state": 42}),
        "KNN": (KNeighborsClassifier, {"n_neighbors": 5}),
        "Naive Bayes": (GaussianNB, {}),
        "AdaBoost": (AdaBoostClassifier, {"n_estimators": 50, "random_state": 42}),
    } if HAS_SKLEARN else {}

    REGRESSORS = {
        "Ridge": (Ridge, {"alpha": 1.0}),
        "Lasso": (Lasso, {"alpha": 1.0, "max_iter": 1000}),
        "ElasticNet": (ElasticNet, {"alpha": 1.0, "max_iter": 1000}),
        "Random Forest": (RandomForestRegressor, {"n_estimators": 100, "random_state": 42, "n_jobs": -1}),
        "Gradient Boosting": (GradientBoostingRegressor, {"n_estimators": 100, "random_state": 42}),
        "Extra Trees": (ExtraTreesRegressor, {"n_estimators": 100, "random_state": 42, "n_jobs": -1}),
        "Decision Tree": (DecisionTreeRegressor, {"random_state": 42}),
        "KNN": (KNeighborsRegressor, {"n_neighbors": 5}),
        "AdaBoost": (AdaBoostRegressor, {"n_estimators": 50, "random_state": 42}),
    } if HAS_SKLEARN else {}

    def run(self, df: pd.DataFrame, target: str, task: str = "auto",
            test_size: float = 0.2, cv_folds: int = 5,
            selected_models: List[str] = None) -> AutoMLReport:
        """Run AutoML comparison."""
        if not HAS_SKLEARN:
            raise ImportError("scikit-learn required")

        # Detect task type
        if task == "auto":
            n_unique = df[target].nunique()
            task = "classification" if n_unique <= 20 or df[target].dtype == "object" else "regression"

        # Prepare data
        X, y, feature_cols = self._prepare_data(df, target, task)
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=test_size, random_state=42)

        # Scale features
        scaler = StandardScaler()
        X_train_s = scaler.fit_transform(X_train)
        X_test_s = scaler.transform(X_test)

        # Select models
        model_registry = self.CLASSIFIERS if task == "classification" else self.REGRESSORS
        if selected_models:
            model_registry = {k: v for k, v in model_registry.items() if k in selected_models}

        # Train and evaluate each model
        results = []
        for name, (cls, params) in model_registry.items():
            try:
                result = self._train_model(name, cls, params, X_train_s, X_test_s,
                                           y_train, y_test, task, cv_folds, feature_cols)
                results.append(result)
            except Exception as e:
                st.warning(f"Model '{name}' failed: {str(e)[:80]}")

        if not results:
            raise ValueError("All models failed.")

        # Sort by primary metric
        metric_key = "accuracy" if task == "classification" else "r2"
        results.sort(key=lambda r: r.test_metrics.get(metric_key, 0), reverse=True)

        return AutoMLReport(
            task=task,
            target_column=target,
            n_models=len(results),
            results=results,
            best_model=results[0],
            feature_columns=feature_cols,
            data_summary={
                "total_rows": len(df),
                "train_rows": len(X_train),
                "test_rows": len(X_test),
                "features": len(feature_cols),
            },
        )

    def _prepare_data(self, df: pd.DataFrame, target: str, task: str):
        """Prepare features and target."""
        feature_cols = [c for c in df.columns if c != target]
        X = df[feature_cols].copy()
        y = df[target].copy()

        # Encode categorical features
        for col in X.select_dtypes(include=["object", "category"]).columns:
            le = LabelEncoder()
            X[col] = le.fit_transform(X[col].astype(str))

        # Encode target for classification
        if task == "classification" and y.dtype == "object":
            le = LabelEncoder()
            y = pd.Series(le.fit_transform(y.astype(str)))

        # Fill NaN
        X = X.fillna(X.median(numeric_only=True))
        for col in X.select_dtypes(include=["object"]).columns:
            X[col] = X[col].fillna("MISSING")

        # Drop non-numeric remaining
        X = X.select_dtypes(include=[np.number])
        feature_cols = X.columns.tolist()

        return X, y, feature_cols

    def _train_model(self, name, cls, params, X_train, X_test, y_train, y_test,
                     task, cv_folds, feature_cols) -> ModelResult:
        """Train a single model and evaluate."""
        model = cls(**params)

        # Time training
        t0 = time.time()
        model.fit(X_train, y_train)
        train_time = time.time() - t0

        # Cross-validation
        scoring = "accuracy" if task == "classification" else "r2"
        cv = cross_val_score(model, X_train, y_train, cv=min(cv_folds, len(X_train)), scoring=scoring)

        # Test predictions
        y_pred = model.predict(X_test)
        metrics = self._compute_metrics(y_test, y_pred, task)

        # Feature importance
        fi = None
        if hasattr(model, "feature_importances_"):
            imp = model.feature_importances_
            fi = {col: round(float(v) * 100, 2) for col, v in zip(feature_cols, imp)}
            fi = dict(sorted(fi.items(), key=lambda x: x[1], reverse=True))
        elif hasattr(model, "coef_"):
            coef = np.abs(model.coef_)
            if coef.ndim > 1:
                coef = coef.mean(axis=0)
            fi = {col: round(float(v), 4) for col, v in zip(feature_cols, coef)}
            fi = dict(sorted(fi.items(), key=lambda x: x[1], reverse=True))

        return ModelResult(
            name=name,
            model_type=cls.__name__,
            task=task,
            train_time=train_time,
            cv_score_mean=float(cv.mean()),
            cv_score_std=float(cv.std()),
            test_metrics=metrics,
            feature_importance=fi,
            params=params,
        )

    def _compute_metrics(self, y_true, y_pred, task) -> Dict[str, float]:
        """Compute evaluation metrics."""
        if task == "classification":
            avg = "weighted" if len(np.unique(y_true)) > 2 else "binary"
            return {
                "accuracy": round(accuracy_score(y_true, y_pred), 4),
                "f1": round(f1_score(y_true, y_pred, average=avg, zero_division=0), 4),
                "precision": round(precision_score(y_true, y_pred, average=avg, zero_division=0), 4),
                "recall": round(recall_score(y_true, y_pred, average=avg, zero_division=0), 4),
            }
        else:
            return {
                "r2": round(r2_score(y_true, y_pred), 4),
                "rmse": round(np.sqrt(mean_squared_error(y_true, y_pred)), 4),
                "mae": round(mean_absolute_error(y_true, y_pred), 4),
            }


def render_advanced_automl_ui(df: pd.DataFrame, lang: str = "ar"):
    """Render Advanced AutoML UI."""
    st.markdown("""
    <div style="background:linear-gradient(135deg,rgba(245,158,11,0.12),rgba(239,68,68,0.08));
                border:1px solid rgba(245,158,11,0.3); border-radius:16px; padding:1.25rem; margin-bottom:1rem;">
        <h3 style="margin:0; color:#f59e0b;">🏆 Advanced AutoML Arena</h3>
        <p style="margin:0.3rem 0 0; color:#94a3b8; font-size:0.88rem;">
            Multi-algorithm comparison — train, evaluate, and rank 8+ models automatically.
        </p>
    </div>
    """, unsafe_allow_html=True)

    if not HAS_SKLEARN:
        st.error("scikit-learn is required. Install: `pip install scikit-learn`")
        return

    # Settings
    col1, col2, col3 = st.columns(3)
    with col1:
        target = st.selectbox("Target Column", df.columns.tolist(), key="aaml_target")
    with col2:
        task = st.selectbox("Task Type", ["auto", "classification", "regression"], key="aaml_task")
    with col3:
        test_size = st.slider("Test Size", 0.1, 0.4, 0.2, 0.05, key="aaml_test")

    # Model selection
    all_models = list(AdvancedAutoMLEngine.CLASSIFIERS.keys())
    selected = st.multiselect("Models to Compare",
                               all_models,
                               default=all_models,
                               key="aaml_models")

    if st.button("🚀 Run AutoML Arena", key="aaml_run", use_container_width=True):
        engine = AdvancedAutoMLEngine()
        progress = st.progress(0, "Training models...")
        try:
            report = engine.run(df, target, task=task, test_size=test_size,
                               selected_models=selected if selected else None)
            progress.progress(100, "Complete!")
            st.session_state["aaml_report"] = report
        except Exception as e:
            st.error(f"Error: {e}")
            return

    report = st.session_state.get("aaml_report")
    if report is None:
        st.info("Select a target column and click Run.")
        return

    # Results
    res_tabs = st.tabs(["🏅 Leaderboard", "📊 Comparison", "🎯 Best Model", "📈 Feature Importance"])

    with res_tabs[0]:
        _render_leaderboard(report)
    with res_tabs[1]:
        _render_comparison(report)
    with res_tabs[2]:
        _render_best_model(report)
    with res_tabs[3]:
        _render_automl_fi(report)


def _render_leaderboard(report: AutoMLReport):
    """Render model leaderboard."""
    st.subheader(f"🏅 Model Leaderboard ({report.task.title()})")

    c1, c2, c3 = st.columns(3)
    c1.metric("Best Model", report.best_model.name)
    metric_key = "accuracy" if report.task == "classification" else "r2"
    c2.metric(metric_key.upper(), f"{report.best_model.test_metrics[metric_key]:.4f}")
    c3.metric("Models Tested", report.n_models)

    data = []
    for i, r in enumerate(report.results):
        row = {"Rank": f"#{i+1}", "Model": r.name, "Train Time": f"{r.train_time:.2f}s",
               f"CV {metric_key}": f"{r.cv_score_mean:.4f} ± {r.cv_score_std:.4f}"}
        row.update({k.upper(): f"{v:.4f}" for k, v in r.test_metrics.items()})
        data.append(row)

    st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)


def _render_comparison(report: AutoMLReport):
    """Render visual comparison."""
    metric_key = "accuracy" if report.task == "classification" else "r2"

    # Bar chart comparison
    names = [r.name for r in report.results]
    scores = [r.test_metrics[metric_key] for r in report.results]

    fig = px.bar(x=names, y=scores, template="plotly_dark",
                 color=scores, color_continuous_scale=["#ef4444", "#f59e0b", "#10b981"],
                 labels={"x": "Model", "y": metric_key.upper()})
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      height=400, margin=dict(l=20, r=20, t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)

    # Training time comparison
    times = [r.train_time for r in report.results]
    fig2 = px.bar(x=names, y=times, template="plotly_dark",
                  color_discrete_sequence=["#8b5cf6"],
                  labels={"x": "Model", "y": "Train Time (s)"})
    fig2.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                       height=300, margin=dict(l=20, r=20, t=20, b=20))
    st.plotly_chart(fig2, use_container_width=True)

    # Radar chart for multi-metric
    if report.task == "classification":
        metrics = ["accuracy", "f1", "precision", "recall"]
    else:
        metrics = ["r2", "rmse", "mae"]

    for r in report.results[:3]:
        fig3 = go.Figure()
        vals = [r.test_metrics.get(m, 0) for m in metrics]
        fig3.add_trace(go.Scatterpolar(r=vals + [vals[0]], theta=metrics + [metrics[0]],
                                        fill="toself", name=r.name))
        fig3.update_layout(template="plotly_dark", height=300, title=r.name,
                           paper_bgcolor="rgba(0,0,0,0)", polar=dict(bgcolor="rgba(0,0,0,0)"),
                           margin=dict(l=40, r=40, t=50, b=20))


def _render_best_model(report: AutoMLReport):
    """Render best model details."""
    best = report.best_model
    st.subheader(f"🥇 Best: {best.name}")

    st.markdown(f"""
    <div style="background:rgba(16,185,129,0.1); border:1px solid rgba(16,185,129,0.3);
                border-radius:12px; padding:1rem; margin:0.5rem 0;">
        <strong style="color:#10b981;">Task:</strong> {report.task.title()}<br>
        <strong style="color:#10b981;">Target:</strong> {report.target_column}<br>
        <strong style="color:#10b981;">Algorithm:</strong> {best.model_type}<br>
        <strong style="color:#10b981;">Train Time:</strong> {best.train_time:.3f}s<br>
        <strong style="color:#10b981;">CV Score:</strong> {best.cv_score_mean:.4f} ± {best.cv_score_std:.4f}
    </div>
    """, unsafe_allow_html=True)

    st.subheader("Test Metrics")
    cols = st.columns(len(best.test_metrics))
    for i, (k, v) in enumerate(best.test_metrics.items()):
        cols[i].metric(k.upper(), f"{v:.4f}")

    st.subheader("Data Summary")
    for k, v in report.data_summary.items():
        st.caption(f"**{k}**: {v}")


def _render_automl_fi(report: AutoMLReport):
    """Render feature importance from best model."""
    best = report.best_model
    if not best.feature_importance:
        st.info("Feature importance not available for this model type.")
        return

    st.subheader(f"Feature Importance ({best.name})")
    fi = best.feature_importance
    fi_df = pd.DataFrame([{"Feature": k, "Importance": v} for k, v in fi.items()])
    fi_df = fi_df.sort_values("Importance", ascending=True).tail(20)

    fig = px.bar(fi_df, y="Feature", x="Importance", orientation="h",
                 template="plotly_dark", color="Importance",
                 color_continuous_scale=["#1a2340", "#f59e0b"])
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      height=max(300, len(fi_df) * 28),
                      margin=dict(l=20, r=20, t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)
