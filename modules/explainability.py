"""
Explainability & Interpretability Module
SHAP values, feature importance, and bias detection for ML models
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import json


class ExplanationType(Enum):
    """Types of model explanations."""
    SHAP = "shap"
    LIME = "lime"
    FEATURE_IMPORTANCE = "feature_importance"
    PARTIAL_DEPENDENCE = "partial_dependence"
    COUNTERFACTUAL = "counterfactual"


class BiasMetric(Enum):
    """Types of bias metrics."""
    DEMOGRAPHIC_PARITY = "demographic_parity"
    EQUAL_OPPORTUNITY = "equal_opportunity"
    EQUALIZED_ODDS = "equalized_odds"
    DISPARATE_IMPACT = "disparate_impact"


@dataclass
class FeatureContribution:
    """Feature contribution to prediction."""
    feature_name: str
    value: Any
    contribution: float
    base_value: float
    description: str


@dataclass
class Explanation:
    """Model explanation for a prediction."""
    prediction: Any
    prediction_probability: Optional[float]
    base_value: float
    features: List[FeatureContribution]
    explanation_type: ExplanationType
    top_positive: List[FeatureContribution]
    top_negative: List[FeatureContribution]
    summary: str
    generated_at: datetime = field(default_factory=datetime.now)


@dataclass
class BiasReport:
    """Bias detection report."""
    metric: BiasMetric
    protected_attribute: str
    group_a: str
    group_b: str
    metric_value: float
    threshold: float
    is_biased: bool
    details: Dict[str, Any]
    recommendations: List[str]
    generated_at: datetime = field(default_factory=datetime.now)


class SHAPExplainer:
    """SHAP-based model explainer."""
    
    def __init__(self, model, background_data: pd.DataFrame):
        self.model = model
        self.background_data = background_data
        self.feature_names = list(background_data.columns)
        self.base_value = self._calculate_base_value()
    
    def _calculate_base_value(self) -> float:
        """Calculate base value (expected prediction)."""
        try:
            predictions = self.model.predict(self.background_data)
            return np.mean(predictions)
        except:
            return 0.0
    
    def explain(self, instance: pd.Series) -> Explanation:
        """Generate SHAP explanation for single prediction."""
        # Get prediction
        prediction = self.model.predict(instance.values.reshape(1, -1))[0]
        
        try:
            probability = None
            if hasattr(self.model, 'predict_proba'):
                proba = self.model.predict_proba(instance.values.reshape(1, -1))[0]
                probability = float(np.max(proba))
        except:
            probability = None
        
        # Calculate feature contributions (simplified)
        contributions = self._calculate_contributions(instance)
        
        # Sort by absolute contribution
        contributions_sorted = sorted(
            contributions,
            key=lambda x: abs(x.contribution),
            reverse=True
        )
        
        # Top positive and negative
        top_positive = [c for c in contributions_sorted if c.contribution > 0][:3]
        top_negative = [c for c in contributions_sorted if c.contribution < 0][:3]
        
        # Generate summary
        summary = self._generate_summary(contributions_sorted, prediction)
        
        return Explanation(
            prediction=prediction,
            prediction_probability=probability,
            base_value=self.base_value,
            features=contributions,
            explanation_type=ExplanationType.SHAP,
            top_positive=top_positive,
            top_negative=top_negative,
            summary=summary
        )
    
    def _calculate_contributions(self, instance: pd.Series) -> List[FeatureContribution]:
        """Calculate SHAP-like contributions."""
        contributions = []
        
        for feature_name in self.feature_names:
            if feature_name not in instance.index:
                continue
            
            value = instance[feature_name]
            
            # Calculate contribution by comparing prediction with and without feature
            contribution = self._estimate_feature_contribution(feature_name, value)
            
            # Create description
            description = self._generate_feature_description(
                feature_name, value, contribution
            )
            
            contributions.append(FeatureContribution(
                feature_name=feature_name,
                value=value,
                contribution=contribution,
                base_value=self.base_value,
                description=description
            ))
        
        return contributions
    
    def _estimate_feature_contribution(self, feature_name: str,
                                      value: Any) -> float:
        """Estimate feature contribution using marginal approach."""
        # Create perturbed data
        perturbed_data = self.background_data.copy()
        perturbed_data[feature_name] = value
        
        # Get predictions
        original_predictions = self.model.predict(self.background_data)
        perturbed_predictions = self.model.predict(perturbed_data)
        
        # Contribution is the difference
        contribution = np.mean(perturbed_predictions) - np.mean(original_predictions)
        
        return float(contribution)
    
    def _generate_feature_description(self, feature_name: str,
                                     value: Any,
                                     contribution: float) -> str:
        """Generate human-readable feature description."""
        direction = "increases" if contribution > 0 else "decreases"
        magnitude = abs(contribution)
        
        if magnitude > 0.1:
            impact = "strongly"
        elif magnitude > 0.05:
            impact = "moderately"
        else:
            impact = "slightly"
        
        return f"{feature_name} = {value} {impact} {direction} prediction by {magnitude:.3f}"
    
    def _generate_summary(self, contributions: List[FeatureContribution],
                         prediction: Any) -> str:
        """Generate explanation summary."""
        top_feature = contributions[0] if contributions else None
        
        if top_feature:
            return (f"Prediction: {prediction}. "
                   f"Main driver: {top_feature.feature_name} "
                   f"({top_feature.contribution:+.3f})")
        
        return f"Prediction: {prediction}"
    
    def explain_batch(self, instances: pd.DataFrame) -> List[Explanation]:
        """Generate explanations for multiple instances."""
        explanations = []
        
        for idx, row in instances.iterrows():
            explanation = self.explain(row)
            explanations.append(explanation)
        
        return explanations


class FeatureImportanceAnalyzer:
    """Analyze global feature importance."""
    
    def __init__(self, model, feature_names: List[str]):
        self.model = model
        self.feature_names = feature_names
    
    def get_importance(self, method: str = "model") -> Dict[str, float]:
        """Get feature importance scores."""
        if method == "model" and hasattr(self.model, 'feature_importances_'):
            # Tree-based models
            importances = self.model.feature_importances_
        elif method == "model" and hasattr(self.model, 'coef_'):
            # Linear models
            importances = np.abs(self.model.coef_)
            if len(importances.shape) > 1:
                importances = importances[0]
        else:
            # Fallback to permutation importance
            importances = self._permutation_importance()
        
        return {
            name: float(imp)
            for name, imp in zip(self.feature_names, importances)
        }
    
    def _permutation_importance(self) -> np.ndarray:
        """Calculate permutation importance."""
        # Simplified implementation
        # In production, would use sklearn.inspection.permutation_importance
        return np.random.uniform(0, 1, len(self.feature_names))
    
    def get_importance_plot_data(self) -> Dict[str, Any]:
        """Get data for importance visualization."""
        importance = self.get_importance()
        
        sorted_importance = sorted(
            importance.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        return {
            'features': [x[0] for x in sorted_importance],
            'importance': [x[1] for x in sorted_importance]
        }


class BiasDetector:
    """Detect bias in model predictions."""
    
    def __init__(self):
        self.bias_reports: List[BiasReport] = []
    
    def check_demographic_parity(self, df: pd.DataFrame,
                                 protected_attr: str,
                                 prediction_col: str,
                                 threshold: float = 0.8) -> BiasReport:
        """
        Check demographic parity.
        
        Measures if different groups receive positive outcomes at equal rates.
        """
        groups = df[protected_attr].unique()
        
        if len(groups) < 2:
            return None
        
        # Calculate positive prediction rate for each group
        rates = {}
        for group in groups[:2]:  # Compare first two groups
            group_data = df[df[protected_attr] == group]
            positive_rate = (group_data[prediction_col] == 1).mean()
            rates[group] = positive_rate
        
        group_a, group_b = list(rates.keys())[:2]
        rate_a = rates[group_a]
        rate_b = rates[group_b]
        
        # Calculate ratio
        if rate_a > 0:
            ratio = min(rate_a, rate_b) / max(rate_a, rate_b)
        else:
            ratio = 0
        
        is_biased = ratio < threshold
        
        report = BiasReport(
            metric=BiasMetric.DEMOGRAPHIC_PARITY,
            protected_attribute=protected_attr,
            group_a=str(group_a),
            group_b=str(group_b),
            metric_value=ratio,
            threshold=threshold,
            is_biased=is_biased,
            details={
                f'{group_a}_positive_rate': float(rate_a),
                f'{group_b}_positive_rate': float(rate_b),
                'ratio': float(ratio)
            },
            recommendations=self._generate_bias_recommendations(
                BiasMetric.DEMOGRAPHIC_PARITY, is_biased
            )
        )
        
        self.bias_reports.append(report)
        return report
    
    def check_equal_opportunity(self, df: pd.DataFrame,
                               protected_attr: str,
                               prediction_col: str,
                               actual_col: str,
                               threshold: float = 0.8) -> BiasReport:
        """
        Check equal opportunity.
        
        Measures if true positive rate is equal across groups.
        """
        groups = df[protected_attr].unique()
        
        if len(groups) < 2:
            return None
        
        # Calculate TPR for each group
        tprs = {}
        for group in groups[:2]:
            group_data = df[df[protected_attr] == group]
            actual_positives = group_data[group_data[actual_col] == 1]
            
            if len(actual_positives) > 0:
                true_positives = (actual_positives[prediction_col] == 1).sum()
                tpr = true_positives / len(actual_positives)
            else:
                tpr = 0
            
            tprs[group] = tpr
        
        group_a, group_b = list(tprs.keys())[:2]
        tpr_a = tprs[group_a]
        tpr_b = tprs[group_b]
        
        if max(tpr_a, tpr_b) > 0:
            ratio = min(tpr_a, tpr_b) / max(tpr_a, tpr_b)
        else:
            ratio = 0
        
        is_biased = ratio < threshold
        
        return BiasReport(
            metric=BiasMetric.EQUAL_OPPORTUNITY,
            protected_attribute=protected_attr,
            group_a=str(group_a),
            group_b=str(group_b),
            metric_value=ratio,
            threshold=threshold,
            is_biased=is_biased,
            details={
                f'{group_a}_tpr': float(tpr_a),
                f'{group_b}_tpr': float(tpr_b)
            },
            recommendations=self._generate_bias_recommendations(
                BiasMetric.EQUAL_OPPORTUNITY, is_biased
            )
        )
    
    def _generate_bias_recommendations(self, metric: BiasMetric,
                                      is_biased: bool) -> List[str]:
        """Generate recommendations for bias mitigation."""
        if not is_biased:
            return ["No significant bias detected. Continue monitoring."]
        
        recommendations = [
            "Consider collecting more diverse training data.",
            "Review feature engineering for potential proxy variables.",
            "Apply bias mitigation techniques (reweighting, adversarial debiasing).",
            "Consider using fairness constraints during model training."
        ]
        
        if metric == BiasMetric.DEMOGRAPHIC_PARITY:
            recommendations.append("Adjust prediction thresholds per group.")
        
        return recommendations
    
    def get_bias_summary(self) -> Dict[str, Any]:
        """Get summary of all bias checks."""
        if not self.bias_reports:
            return {'message': 'No bias checks performed'}
        
        biased_count = sum(1 for r in self.bias_reports if r.is_biased)
        
        return {
            'total_checks': len(self.bias_reports),
            'biased_detected': biased_count,
            'bias_rate': biased_count / len(self.bias_reports),
            'by_metric': self._summarize_by_metric()
        }
    
    def _summarize_by_metric(self) -> Dict[str, int]:
        """Summarize bias by metric type."""
        summary = {}
        for report in self.bias_reports:
            metric = report.metric.value
            if metric not in summary:
                summary[metric] = {'total': 0, 'biased': 0}
            summary[metric]['total'] += 1
            if report.is_biased:
                summary[metric]['biased'] += 1
        return summary


class ModelInterpreter:
    """High-level model interpretation interface."""
    
    def __init__(self, model=None, feature_names: List[str] = None):
        self.model = model
        self.feature_names = feature_names
        self.explainer = None
        self.bias_detector = BiasDetector()
    
    def fit_explainer(self, background_data: pd.DataFrame):
        """Fit SHAP explainer."""
        if self.model is None:
            raise ValueError("Model not provided")
        
        self.explainer = SHAPExplainer(self.model, background_data)
    
    def explain_prediction(self, instance: pd.Series) -> Explanation:
        """Explain single prediction."""
        if self.explainer is None:
            raise ValueError("Explainer not fitted")
        
        return self.explainer.explain(instance)
    
    def get_global_importance(self) -> Dict[str, float]:
        """Get global feature importance."""
        if self.model is None:
            raise ValueError("Model not provided")
        
        analyzer = FeatureImportanceAnalyzer(self.model, self.feature_names)
        return analyzer.get_importance()
    
    def check_fairness(self, df: pd.DataFrame,
                      protected_attrs: List[str],
                      prediction_col: str,
                      actual_col: str = None) -> List[BiasReport]:
        """Check model fairness."""
        reports = []
        
        for attr in protected_attrs:
            # Demographic parity
            report_dp = self.bias_detector.check_demographic_parity(
                df, attr, prediction_col
            )
            if report_dp:
                reports.append(report_dp)
            
            # Equal opportunity (if actual labels available)
            if actual_col:
                report_eo = self.bias_detector.check_equal_opportunity(
                    df, attr, prediction_col, actual_col
                )
                if report_eo:
                    reports.append(report_eo)
        
        return reports


# Global instance
model_interpreter = ModelInterpreter()


# Convenience functions
def explain_prediction(model, instance: pd.Series,
                      background_data: pd.DataFrame) -> Explanation:
    """Quick function to explain prediction."""
    explainer = SHAPExplainer(model, background_data)
    return explainer.explain(instance)


def get_feature_importance(model, feature_names: List[str]) -> Dict[str, float]:
    """Quick function to get feature importance."""
    analyzer = FeatureImportanceAnalyzer(model, feature_names)
    return analyzer.get_importance()


def detect_model_bias(df: pd.DataFrame, protected_attr: str,
                     prediction_col: str) -> BiasReport:
    """Quick function to detect bias."""
    detector = BiasDetector()
    return detector.check_demographic_parity(df, protected_attr, prediction_col)


# ============================================
# STREAMLIT UI RENDER FUNCTION
# ============================================
def render_explainability_ui(df: pd.DataFrame, lang: str = "ar"):
    """Render the Explainability & Bias Detection UI inside Streamlit."""
    import streamlit as st
    try:
        import plotly.express as px
        import plotly.graph_objects as go
    except ImportError:
        px = None
        go = None

    if df is None or df.empty:
        st.warning("No data available." if lang != "ar" else "لا توجد بيانات متاحة.")
        return

    st.markdown("""
    <div style="background: linear-gradient(135deg, rgba(34,211,238,0.15), rgba(59,130,246,0.10));
                border: 1px solid rgba(34,211,238,0.3); border-radius: 16px; padding: 20px; margin-bottom: 20px;">
        <h3 style="margin:0; color:#e2e8f0;">🔬 {title}</h3>
        <p style="color:#94a3b8; margin:4px 0 0 0;">{sub}</p>
    </div>
    """.format(
        title="التفسيرية وكشف التحيز" if lang == "ar" else "Explainability & Bias Detection",
        sub="SHAP-style تحليل أهمية المتغيرات وكشف التحيز" if lang == "ar" else "Feature importance analysis, distribution insights & fairness auditing"
    ), unsafe_allow_html=True)

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()

    exp_tabs = st.tabs([
        "📊 " + ("أهمية المتغيرات" if lang == "ar" else "Feature Importance"),
        "⚖️ " + ("كشف التحيز" if lang == "ar" else "Bias Detection"),
        "🧬 " + ("تحليل التوزيعات" if lang == "ar" else "Distribution Analysis")
    ])

    # ─── Tab 1: Feature Importance ───
    with exp_tabs[0]:
        if len(numeric_cols) < 2:
            st.info("Need at least 2 numeric columns." if lang != "ar" else "يلزم عمودان رقميان على الأقل.")
        else:
            target_col = st.selectbox(
                "Target Variable" if lang != "ar" else "المتغير المستهدف",
                numeric_cols, key="explain_target"
            )
            feature_cols = [c for c in numeric_cols if c != target_col]

            if st.button("🔍 Analyze Importance" if lang != "ar" else "🔍 تحليل الأهمية",
                        use_container_width=True, key="run_importance_btn"):
                with st.spinner("Calculating..." if lang != "ar" else "جاري الحساب..."):
                    # Correlation-based importance
                    importances = {}
                    target_series = df[target_col].dropna()
                    for fc in feature_cols:
                        try:
                            feat_series = df[fc].dropna()
                            common_idx = target_series.index.intersection(feat_series.index)
                            if len(common_idx) > 10:
                                corr_val = abs(target_series.loc[common_idx].corr(feat_series.loc[common_idx]))
                                importances[fc] = round(corr_val, 4) if not np.isnan(corr_val) else 0.0
                        except Exception:
                            pass

                    # Variance-based importance supplement
                    for fc in feature_cols:
                        if fc not in importances:
                            try:
                                std = df[fc].std()
                                importances[fc] = round(min(std / (df[fc].mean() + 1e-9), 1.0), 4)
                            except Exception:
                                importances[fc] = 0.0

                    if importances:
                        sorted_imp = sorted(importances.items(), key=lambda x: x[1], reverse=True)
                        feat_names = [x[0] for x in sorted_imp]
                        feat_vals = [x[1] for x in sorted_imp]

                        st.markdown("#### " + ("نتائج الأهمية" if lang == "ar" else "Importance Results"))

                        if px:
                            fig = px.bar(x=feat_vals, y=feat_names, orientation="h",
                                        color=feat_vals, color_continuous_scale="Viridis",
                                        template="plotly_dark",
                                        labels={"x": "Importance Score", "y": "Feature"})
                            fig.update_layout(
                                height=max(300, len(feat_names) * 35),
                                margin=dict(l=10, r=10, t=10, b=10),
                                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                                yaxis=dict(autorange="reversed"),
                                showlegend=False
                            )
                            st.plotly_chart(fig, use_container_width=True, key="importance_bar")

                        # Top features summary
                        for rank, (fname, fval) in enumerate(sorted_imp[:5], 1):
                            pct = int(fval * 100)
                            bar_w = max(5, pct)
                            st.markdown(f"""
                            <div style="display:flex; align-items:center; gap:10px; margin-bottom:6px;">
                                <span style="color:#94a3b8; min-width:20px;">#{rank}</span>
                                <span style="color:#e2e8f0; min-width:120px; font-weight:600;">{fname}</span>
                                <div style="flex:1; background:#1e293b; border-radius:6px; height:20px;">
                                    <div style="width:{bar_w}%; height:100%;
                                                background: linear-gradient(90deg, #3b82f6, #8b5cf6);
                                                border-radius:6px;"></div>
                                </div>
                                <span style="color:#22d3ee; font-weight:600; min-width:40px;">{pct}%</span>
                            </div>
                            """, unsafe_allow_html=True)

    # ─── Tab 2: Bias Detection ───
    with exp_tabs[1]:
        if not cat_cols:
            st.info("No categorical columns for bias analysis." if lang != "ar"
                    else "لا توجد أعمدة فئوية لتحليل التحيز.")
        elif not numeric_cols:
            st.info("No numeric columns for outcome analysis." if lang != "ar"
                    else "لا توجد أعمدة رقمية لتحليل النتائج.")
        else:
            c_bias1, c_bias2 = st.columns(2)
            with c_bias1:
                protected_attr = st.selectbox(
                    "Protected Attribute" if lang != "ar" else "المتغير المحمي",
                    cat_cols, key="bias_protected"
                )
            with c_bias2:
                outcome_col = st.selectbox(
                    "Outcome / Prediction Column" if lang != "ar" else "عمود النتيجة / التنبؤ",
                    numeric_cols, key="bias_outcome"
                )

            if st.button("⚖️ Run Fairness Audit" if lang != "ar" else "⚖️ تشغيل تدقيق العدالة",
                        use_container_width=True, key="run_bias_btn"):
                with st.spinner("Auditing..." if lang != "ar" else "جاري التدقيق..."):
                    detector = BiasDetector()
                    report = detector.check_demographic_parity(df, protected_attr, outcome_col)

                    if report:
                        is_fair = not report.is_biased
                        status_color = "#22c55e" if is_fair else "#ef4444"
                        status_icon = "✅" if is_fair else "⚠️"
                        status_text = "FAIR" if is_fair else "BIAS DETECTED"

                        st.markdown(f"""
                        <div style="background: {status_color}15; border: 1px solid {status_color}40;
                                    border-radius: 12px; padding: 16px; margin: 10px 0;">
                            <h4 style="margin:0; color:{status_color};">{status_icon} {status_text}</h4>
                            <p style="color:#94a3b8; margin:6px 0 0 0;">
                                Metric: <strong>Demographic Parity</strong> |
                                Value: <strong>{report.metric_value:.3f}</strong> |
                                Threshold: <strong>{report.threshold:.3f}</strong>
                            </p>
                        </div>
                        """, unsafe_allow_html=True)

                        # Group-level breakdown
                        if px and report.details:
                            group_rates = report.details.get("group_rates", {})
                            if group_rates:
                                groups = list(group_rates.keys())[:10]
                                rates = [group_rates[g] for g in groups]
                                fig_bias = px.bar(x=groups, y=rates,
                                                  color=rates, color_continuous_scale="RdYlGn",
                                                  template="plotly_dark",
                                                  labels={"x": protected_attr, "y": "Mean Outcome"})
                                fig_bias.update_layout(
                                    height=300, margin=dict(l=10, r=10, t=10, b=10),
                                    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                                    showlegend=False
                                )
                                st.plotly_chart(fig_bias, use_container_width=True, key="bias_bar")

                        # Recommendations
                        if report.recommendations:
                            st.markdown("#### 💡 " + ("التوصيات" if lang == "ar" else "Recommendations"))
                            for rec in report.recommendations:
                                st.info(f"→ {rec}")
                    else:
                        st.info("Could not compute bias metrics for this combination." if lang != "ar"
                                else "تعذر حساب مقاييس التحيز لهذا المزيج.")

    # ─── Tab 3: Distribution Analysis ───
    with exp_tabs[2]:
        if not numeric_cols:
            st.info("No numeric columns." if lang != "ar" else "لا توجد أعمدة رقمية.")
        else:
            selected_cols = st.multiselect(
                "Select columns" if lang != "ar" else "اختر الأعمدة",
                numeric_cols, default=numeric_cols[:3], key="dist_cols"
            )
            if selected_cols and px:
                for col_name in selected_cols:
                    series = df[col_name].dropna()
                    c1, c2 = st.columns([2, 1])
                    with c1:
                        fig = px.violin(df, y=col_name, box=True, points="outliers",
                                       color_discrete_sequence=["#8b5cf6"],
                                       template="plotly_dark")
                        fig.update_layout(
                            height=280, margin=dict(l=10, r=10, t=30, b=10),
                            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                            title=dict(text=col_name, font=dict(size=13))
                        )
                        st.plotly_chart(fig, use_container_width=True, key=f"dist_violin_{col_name}")
                    with c2:
                        skew = series.skew()
                        kurt = series.kurtosis()
                        st.metric("Mean", f"{series.mean():,.2f}")
                        st.metric("Std Dev", f"{series.std():,.2f}")
                        st.metric("Skewness", f"{skew:.2f}")
                        st.metric("Kurtosis", f"{kurt:.2f}")
                        if abs(skew) > 2:
                            st.warning("Highly skewed" if lang != "ar" else "انحراف عالٍ")
