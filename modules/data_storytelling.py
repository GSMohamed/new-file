"""
Data Storytelling Engine Module
Provides narrative generation, auto-insights, and automated storytelling from data
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import json


class InsightType(Enum):
    """Types of data insights."""
    TREND = "trend"
    ANOMALY = "anomaly"
    COMPARISON = "comparison"
    CORRELATION = "correlation"
    DISTRIBUTION = "distribution"
    OUTLIER = "outlier"
    PATTERN = "pattern"
    FORECAST = "forecast"


@dataclass
class DataInsight:
    """Individual data insight."""
    type: InsightType
    title: str
    description: str
    confidence: float
    supporting_data: Dict[str, Any]
    recommendation: Optional[str] = None
    severity: str = "info"  # info, warning, critical


@dataclass
class DataStory:
    """Complete data story with narrative."""
    title: str
    subtitle: str
    overview: str
    insights: List[DataInsight]
    narrative_sections: List[str]
    key_takeaways: List[str]
    recommendations: List[str]
    generated_at: datetime = field(default_factory=datetime.now)


class NarrativeGenerator:
    """Generate human-readable narratives from data."""
    
    def __init__(self, language: str = 'ar'):
        self.language = language
        
        # Templates in Arabic and English
        self.templates = {
            'ar': {
                'trend_increasing': "📈 شهد {metric} ارتفاعاً ملحوظاً بنسبة {change}% خلال {period}",
                'trend_decreasing': "📉 انخفض {metric} بنسبة {abs(change)}% خلال {period}",
                'trend_stable': "➡️ استقر {metric} دون تغييرات جوهرية خلال {period}",
                'anomaly_detected': "⚠️ تم رصد قيمة غير طبيعية في {metric}: {value} (المتوقع: {expected})",
                'outlier_found': "🔍 وجدنا قيم شاذة في {column} ({count} قيمة)",
                'correlation_strong': "🔗 علاقة قوية بين {col1} و {col2} (معامل: {coeff:.2f})",
                'top_performer': "🏆 {category} يتصدر القائمة بـ {value}",
                'growth_summary': "📊 النمو الإجمالي: {total_growth}% | المتوسط: {avg_growth}%"
            },
            'en': {
                'trend_increasing': "📈 {metric} increased significantly by {change}% during {period}",
                'trend_decreasing': "📉 {metric} decreased by {abs(change)}% during {period}",
                'trend_stable': "➡️ {metric} remained stable with no significant changes",
                'anomaly_detected': "⚠️ Anomaly detected in {metric}: {value} (expected: {expected})",
                'outlier_found': "🔍 Found {count} outliers in {column}",
                'correlation_strong': "🔗 Strong correlation between {col1} and {col2} (r={coeff:.2f})",
                'top_performer': "🏆 {category} leads with {value}",
                'growth_summary': "📊 Total Growth: {total_growth}% | Average: {avg_growth}%"
            }
        }
    
    def generate_overview(self, df: pd.DataFrame, 
                         date_col: Optional[str] = None) -> str:
        """Generate dataset overview narrative."""
        lang = self.language
        
        row_count = len(df)
        col_count = len(df.columns)
        
        if lang == 'ar':
            overview = f"""
            📋 **نظرة عامة على البيانات**
            
            يحتوي هذا التحليل على **{row_count:,}** سجل across **{col_count}** أعمدة.
            
            **الأعمدة الرئيسية:**
            """
            
            for col in df.columns[:5]:
                dtype = df[col].dtype
                unique = df[col].nunique()
                overview += f"- {col} ({dtype}) - {unique} قيم فريدة\n"
        else:
            overview = f"""
            📋 **Dataset Overview**
            
            This analysis contains **{row_count:,}** records across **{col_count}** columns.
            
            **Key Columns:**
            """
            
            for col in df.columns[:5]:
                dtype = df[col].dtype
                unique = df[col].nunique()
                overview += f"- {col} ({dtype}) - {unique} unique values\n"
        
        return overview
    
    def generate_trend_narrative(self, series: pd.Series, 
                                metric_name: str,
                                period: str = "الفترة المحددة") -> str:
        """Generate narrative about trend."""
        lang = self.language
        templates = self.templates[lang]
        
        # Calculate trend
        if len(series) < 2:
            return ""
        
        first_val = series.iloc[0]
        last_val = series.iloc[-1]
        
        if first_val == 0:
            change_pct = 0
        else:
            change_pct = ((last_val - first_val) / first_val) * 100
        
        if abs(change_pct) < 5:
            template_key = 'trend_stable'
        elif change_pct > 0:
            template_key = 'trend_increasing'
        else:
            template_key = 'trend_decreasing'
        
        return templates[template_key].format(
            metric=metric_name,
            change=round(change_pct, 1),
            period=period
        )
    
    def generate_comparison_narrative(self, categories: List[str],
                                     values: List[float],
                                     metric_name: str) -> str:
        """Generate comparison narrative."""
        lang = self.language
        
        # Find top performer
        max_idx = np.argmax(values)
        top_category = categories[max_idx]
        top_value = values[max_idx]
        
        if lang == 'ar':
            return f"**{top_category}** يتصدر القائمة بقيمة **{top_value:,.2f}** {metric_name}"
        else:
            return f"**{top_category}** leads with **{top_value:,.2f}** {metric_name}"


class AutoInsightEngine:
    """Automatically detect insights in data."""
    
    def __init__(self):
        self.insights: List[DataInsight] = []
    
    def analyze(self, df: pd.DataFrame, 
               focus_columns: Optional[List[str]] = None) -> List[DataInsight]:
        """
        Comprehensive data analysis to find insights.
        
        Returns:
            List of discovered insights
        """
        self.insights = []
        
        # Determine columns to analyze
        if focus_columns:
            numeric_cols = [c for c in focus_columns if df[c].dtype in ['int64', 'float64']]
            cat_cols = [c for c in focus_columns if df[c].dtype == 'object']
        else:
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            cat_cols = df.select_dtypes(include=['object']).columns.tolist()
        
        # Detect trends
        self._detect_trends(df, numeric_cols)
        
        # Detect anomalies
        self._detect_anomalies(df, numeric_cols)
        
        # Find correlations
        self._find_correlations(df, numeric_cols)
        
        # Detect outliers
        self._detect_outliers(df, numeric_cols)
        
        # Top categories
        self._analyze_categories(df, cat_cols)
        
        # Distribution insights
        self._analyze_distributions(df, numeric_cols)
        
        return self.insights
    
    def _detect_trends(self, df: pd.DataFrame, numeric_cols: List[str]):
        """Detect trends in time series or ordered data."""
        for col in numeric_cols[:3]:  # Limit to first 3 numeric columns
            series = df[col].dropna()
            
            if len(series) < 10:
                continue
            
            # Simple trend detection
            first_half = series.iloc[:len(series)//2].mean()
            second_half = series.iloc[len(series)//2:].mean()
            
            if first_half == 0:
                continue
            
            change_pct = ((second_half - first_half) / abs(first_half)) * 100
            
            if abs(change_pct) > 10:  # Significant trend
                trend_type = "increasing" if change_pct > 0 else "decreasing"
                
                insight = DataInsight(
                    type=InsightType.TREND,
                    title=f"Trend Detected in {col}",
                    description=f"{col} shows {trend_type} trend of {abs(change_pct):.1f}%",
                    confidence=min(abs(change_pct) / 100, 1.0),
                    supporting_data={
                        'column': col,
                        'first_half_mean': first_half,
                        'second_half_mean': second_half,
                        'change_pct': change_pct
                    },
                    recommendation=f"Investigate factors driving the {trend_type} trend in {col}"
                )
                
                self.insights.append(insight)
    
    def _detect_anomalies(self, df: pd.DataFrame, numeric_cols: List[str]):
        """Detect anomalies using statistical methods."""
        for col in numeric_cols:
            series = df[col].dropna()
            
            if len(series) < 20:
                continue
            
            mean = series.mean()
            std = series.std()
            
            if std == 0:
                continue
            
            # Z-score > 3 is anomaly
            z_scores = np.abs((series - mean) / std)
            anomalies = series[z_scores > 3]
            
            if len(anomalies) > 0:
                insight = DataInsight(
                    type=InsightType.ANOMALY,
                    title=f"Anomalies in {col}",
                    description=f"Found {len(anomalies)} anomalous values in {col}",
                    confidence=0.9,
                    supporting_data={
                        'column': col,
                        'anomaly_count': len(anomalies),
                        'anomaly_values': anomalies.head(5).tolist(),
                        'mean': mean,
                        'std': std
                    },
                    recommendation=f"Review anomalous values in {col} for data quality issues",
                    severity="warning" if len(anomalies) > 5 else "info"
                )
                
                self.insights.append(insight)
    
    def _find_correlations(self, df: pd.DataFrame, numeric_cols: List[str]):
        """Find significant correlations."""
        if len(numeric_cols) < 2:
            return
        
        # Calculate correlation matrix
        corr_matrix = df[numeric_cols].corr()
        
        # Find strong correlations (abs > 0.7)
        for i in range(len(numeric_cols)):
            for j in range(i + 1, len(numeric_cols)):
                col1 = numeric_cols[i]
                col2 = numeric_cols[j]
                corr = corr_matrix.loc[col1, col2]
                
                if abs(corr) > 0.7:
                    insight = DataInsight(
                        type=InsightType.CORRELATION,
                        title=f"Strong Correlation: {col1} vs {col2}",
                        description=f"{col1} and {col2} are {'positively' if corr > 0 else 'negatively'} correlated (r={corr:.2f})",
                        confidence=abs(corr),
                        supporting_data={
                            'column1': col1,
                            'column2': col2,
                            'correlation': corr
                        },
                        recommendation=f"Consider using {col1} to predict {col2}" if abs(corr) > 0.8 else None
                    )
                    
                    self.insights.append(insight)
    
    def _detect_outliers(self, df: pd.DataFrame, numeric_cols: List[str]):
        """Detect outliers using IQR method."""
        for col in numeric_cols[:3]:
            series = df[col].dropna()
            
            Q1 = series.quantile(0.25)
            Q3 = series.quantile(0.75)
            IQR = Q3 - Q1
            
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            
            outliers = series[(series < lower_bound) | (series > upper_bound)]
            
            if len(outliers) > 0:
                insight = DataInsight(
                    type=InsightType.OUTLIER,
                    title=f"Outliers in {col}",
                    description=f"Found {len(outliers)} outliers in {col} using IQR method",
                    confidence=min(len(outliers) / len(series) * 10, 1.0),
                    supporting_data={
                        'column': col,
                        'outlier_count': len(outliers),
                        'lower_bound': lower_bound,
                        'upper_bound': upper_bound
                    },
                    severity="warning" if len(outliers) > len(series) * 0.05 else "info"
                )
                
                self.insights.append(insight)
    
    def _analyze_categories(self, df: pd.DataFrame, cat_cols: List[str]):
        """Analyze categorical columns."""
        for col in cat_cols[:3]:
            if df[col].nunique() > 50:
                continue  # Skip high cardinality
            
            value_counts = df[col].value_counts()
            
            if len(value_counts) > 0:
                top_category = value_counts.index[0]
                top_count = value_counts.iloc[0]
                percentage = (top_count / len(df)) * 100
                
                if percentage > 50:
                    insight = DataInsight(
                        type=InsightType.DISTRIBUTION,
                        title=f"Dominant Category in {col}",
                        description=f"'{top_category}' dominates {col} with {percentage:.1f}% of records",
                        confidence=percentage / 100,
                        supporting_data={
                            'column': col,
                            'top_category': top_category,
                            'top_count': top_count,
                            'percentage': percentage
                        }
                    )
                    
                    self.insights.append(insight)
    
    def _analyze_distributions(self, df: pd.DataFrame, numeric_cols: List[str]):
        """Analyze value distributions."""
        for col in numeric_cols[:2]:
            series = df[col].dropna()
            
            skewness = series.skew()
            
            if abs(skewness) > 2:
                insight = DataInsight(
                    type=InsightType.DISTRIBUTION,
                    title=f"Skewed Distribution in {col}",
                    description=f"{col} has {'right' if skewness > 0 else 'left'}-skewed distribution (skew={skewness:.2f})",
                    confidence=min(abs(skewness) / 5, 1.0),
                    supporting_data={
                        'column': col,
                        'skewness': skewness,
                        'mean': series.mean(),
                        'median': series.median()
                    },
                    recommendation=f"Consider log transformation for {col}" if abs(skewness) > 3 else None
                )
                
                self.insights.append(insight)


class StorytellingEngine:
    """Main storytelling engine that combines insights into narrative."""
    
    def __init__(self, language: str = 'ar'):
        self.language = language
        self.narrative_generator = NarrativeGenerator(language)
        self.insight_engine = AutoInsightEngine()
    
    def create_story(self, df: pd.DataFrame,
                    title: Optional[str] = None,
                    focus: Optional[str] = None) -> DataStory:
        """
        Create complete data story from DataFrame.
        
        Args:
            df: Input DataFrame
            title: Optional custom title
            focus: Optional focus area (e.g., 'sales', 'growth', 'quality')
            
        Returns:
            DataStory with complete narrative
        """
        # Generate title if not provided
        if not title:
            if self.language == 'ar':
                title = "📊 تحليل البيانات"
            else:
                title = "📊 Data Analysis Story"
        
        # Get insights
        insights = self.insight_engine.analyze(df)
        
        # Generate overview
        overview = self.narrative_generator.generate_overview(df)
        
        # Generate narrative sections
        narrative_sections = []
        
        # Sort insights by confidence
        insights = sorted(insights, key=lambda x: x.confidence, reverse=True)
        
        for insight in insights[:5]:  # Top 5 insights
            section = self._insight_to_narrative(insight)
            narrative_sections.append(section)
        
        # Generate takeaways
        key_takeaways = self._generate_takeaways(insights)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(insights)
        
        return DataStory(
            title=title,
            subtitle=self._generate_subtitle(df),
            overview=overview,
            insights=insights,
            narrative_sections=narrative_sections,
            key_takeaways=key_takeaways,
            recommendations=recommendations
        )
    
    def _insight_to_narrative(self, insight: DataInsight) -> str:
        """Convert insight to narrative text."""
        lang = self.language
        
        if lang == 'ar':
            if insight.type == InsightType.TREND:
                data = insight.supporting_data
                return f"**{insight.title}**: {insight.description}\n\n📈 التوصية: {insight.recommendation or 'مراقبة هذا الاتجاه'}"
            
            elif insight.type == InsightType.ANOMALY:
                return f"**{insight.title}**: ⚠️ {insight.description}\n\n🔍 القيم الشاذة: {insight.supporting_data.get('anomaly_values', [])}"
            
            elif insight.type == InsightType.CORRELATION:
                return f"**{insight.title}**: {insight.description}\n\n💡 يمكن استخدام هذه العلاقة للتنبؤ."
            
            else:
                return f"**{insight.title}**: {insight.description}"
        else:
            return f"**{insight.title}**: {insight.description}"
    
    def _generate_subtitle(self, df: pd.DataFrame) -> str:
        """Generate story subtitle."""
        if self.language == 'ar':
            return f"تحليل {len(df):,} سجل | تم الإنشاء: {datetime.now().strftime('%Y-%m-%d')}"
        else:
            return f"Analysis of {len(df):,} records | Generated: {datetime.now().strftime('%Y-%m-%d')}"
    
    def _generate_takeaways(self, insights: List[DataInsight]) -> List[str]:
        """Generate key takeaways from insights."""
        takeaways = []
        
        for insight in insights[:3]:
            takeaways.append(insight.description)
        
        return takeaways
    
    def _generate_recommendations(self, insights: List[DataInsight]) -> List[str]:
        """Generate recommendations from insights."""
        recommendations = []
        
        for insight in insights:
            if insight.recommendation:
                recommendations.append(insight.recommendation)
        
        if not recommendations:
            if self.language == 'ar':
                recommendations = [
                    "متابعة مراقبة البيانات بشكل دوري",
                    "إعداد تنبيهات للقيم الشاذة",
                    "تحليل العلاقات بين المتغيرات بشكل أعمق"
                ]
            else:
                recommendations = [
                    "Continue monitoring data regularly",
                    "Set up alerts for anomalies",
                    "Investigate variable relationships further"
                ]
        
        return recommendations
    
    def export_story(self, story: DataStory, format: str = 'markdown') -> str:
        """Export story to various formats."""
        if format == 'markdown':
            return self._to_markdown(story)
        elif format == 'html':
            return self._to_html(story)
        elif format == 'json':
            return json.dumps({
                'title': story.title,
                'subtitle': story.subtitle,
                'overview': story.overview,
                'insights': [{
                    'type': i.type.value,
                    'title': i.title,
                    'description': i.description,
                    'confidence': i.confidence
                } for i in story.insights],
                'key_takeaways': story.key_takeaways,
                'recommendations': story.recommendations
            }, indent=2, default=str)
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    def _to_markdown(self, story: DataStory) -> str:
        """Convert story to Markdown."""
        md = f"# {story.title}\n\n"
        md += f"*{story.subtitle}*\n\n"
        md += f"---\n\n"
        md += story.overview + "\n\n"
        md += "## 🔍 Key Insights\n\n"
        
        for section in story.narrative_sections:
            md += section + "\n\n"
        
        md += "## 🎯 Key Takeaways\n\n"
        for takeaway in story.key_takeaways:
            md += f"- {takeaway}\n"
        
        md += "\n## 💡 Recommendations\n\n"
        for rec in story.recommendations:
            md += f"- {rec}\n"
        
        return md
    
    def _to_html(self, story: DataStory) -> str:
        """Convert story to HTML."""
        html = f"""
        <div class="data-story">
            <h1>{story.title}</h1>
            <p class="subtitle">{story.subtitle}</p>
            <div class="overview">{story.overview}</div>
            
            <h2>🔍 Key Insights</h2>
            <div class="insights">
        """
        
        for section in story.narrative_sections:
            html += f'<div class="insight">{section}</div>'
        
        html += """
            </div>
            
            <h2>🎯 Key Takeaways</h2>
            <ul>
        """
        
        for takeaway in story.key_takeaways:
            html += f'<li>{takeaway}</li>'
        
        html += """
            </ul>
            
            <h2>💡 Recommendations</h2>
            <ul>
        """
        
        for rec in story.recommendations:
            html += f'<li>{rec}</li>'
        
        html += """
            </ul>
        </div>
        """
        
        return html


# Global instance
storytelling_engine = StorytellingEngine(language='ar')


# Convenience functions
def tell_data_story(df: pd.DataFrame, title: str = None, language: str = 'ar') -> DataStory:
    """Quick function to generate data story."""
    engine = StorytellingEngine(language)
    return engine.create_story(df, title)


def auto_insights(df: pd.DataFrame) -> List[DataInsight]:
    """Quick function to get auto-generated insights."""
    engine = AutoInsightEngine()
    return engine.analyze(df)


# ============================================
# STREAMLIT UI RENDER FUNCTION
# ============================================
def render_storytelling_ui(df: pd.DataFrame, lang: str = "ar"):
    """Render the Data Storytelling UI inside Streamlit."""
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
    <div style="background: linear-gradient(135deg, rgba(168,85,247,0.15), rgba(59,130,246,0.10));
                border: 1px solid rgba(168,85,247,0.3); border-radius: 16px; padding: 20px; margin-bottom: 20px;">
        <h3 style="margin:0; color:#e2e8f0;">📖 {title}</h3>
        <p style="color:#94a3b8; margin:4px 0 0 0;">{sub}</p>
    </div>
    """.format(
        title="سرد البيانات الآلي" if lang == "ar" else "Automated Data Storytelling",
        sub="يحلل بياناتك ويولّد قصة شاملة مع رؤى وتوصيات" if lang == "ar" else "Analyzes your data and generates a comprehensive story with insights & recommendations"
    ), unsafe_allow_html=True)

    # --- Generate Story ---
    col_title, col_btn = st.columns([3, 1])
    with col_title:
        custom_title = st.text_input(
            "Story Title (optional)" if lang != "ar" else "عنوان القصة (اختياري)",
            placeholder="📊 My Data Story" if lang != "ar" else "📊 تحليل بياناتي",
            key="story_custom_title"
        )
    with col_btn:
        st.write("")
        st.write("")
        generate = st.button("🚀 Generate Story" if lang != "ar" else "🚀 إنشاء القصة", use_container_width=True, key="gen_story_btn")

    if generate or st.session_state.get("_story_cache") is not None:
        with st.spinner("Generating data story..." if lang != "ar" else "جاري إنشاء قصة البيانات..."):
            engine = StorytellingEngine(language=lang)
            story = engine.create_story(df, title=custom_title if custom_title else None)
            st.session_state["_story_cache"] = True

        # --- Overview ---
        st.markdown(f"## {story.title}")
        st.caption(story.subtitle)
        st.markdown(story.overview)

        st.divider()

        # --- Insights Cards ---
        st.markdown("### 🔍 " + ("الرؤى المكتشفة" if lang == "ar" else "Discovered Insights"))

        severity_colors = {"info": "#3b82f6", "warning": "#f59e0b", "critical": "#ef4444"}
        type_icons = {
            "trend": "📈", "anomaly": "⚠️", "comparison": "📊",
            "correlation": "🔗", "distribution": "📉", "outlier": "🔍",
            "pattern": "🧩", "forecast": "🔮"
        }

        if story.insights:
            for i, insight in enumerate(story.insights[:8]):
                icon = type_icons.get(insight.type.value, "💡")
                color = severity_colors.get(insight.severity, "#3b82f6")
                conf_pct = int(insight.confidence * 100)

                st.markdown(f"""
                <div style="background: rgba(30,41,59,0.7); border-left: 4px solid {color};
                            border-radius: 12px; padding: 14px 18px; margin-bottom: 10px;">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <span style="font-weight:700; color:#e2e8f0;">{icon} {insight.title}</span>
                        <span style="background:{color}22; color:{color}; padding:2px 10px;
                               border-radius:8px; font-size:0.8rem;">
                            {insight.type.value.upper()} • {conf_pct}%
                        </span>
                    </div>
                    <p style="color:#94a3b8; margin:6px 0 0 0;">{insight.description}</p>
                    {f'<p style="color:#22d3ee; margin:4px 0 0 0; font-size:0.85rem;">💡 {insight.recommendation}</p>' if insight.recommendation else ''}
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("No significant insights found." if lang != "ar" else "لم يتم العثور على رؤى مهمة.")

        st.divider()

        # --- Distribution Charts ---
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if px and numeric_cols:
            st.markdown("### 📊 " + ("التوزيعات" if lang == "ar" else "Distributions"))
            chart_cols = st.columns(min(3, len(numeric_cols[:3])))
            for idx, col_name in enumerate(numeric_cols[:3]):
                with chart_cols[idx]:
                    fig = px.histogram(df, x=col_name, nbins=30,
                                       color_discrete_sequence=["#8b5cf6"],
                                       template="plotly_dark")
                    fig.update_layout(
                        height=250, margin=dict(l=10, r=10, t=30, b=10),
                        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                        title=dict(text=col_name, font=dict(size=13))
                    )
                    st.plotly_chart(fig, use_container_width=True, key=f"story_hist_{idx}")

        st.divider()

        # --- Correlation Heatmap ---
        if px and len(numeric_cols) >= 2:
            st.markdown("### 🔗 " + ("خريطة الارتباطات" if lang == "ar" else "Correlation Map"))
            corr = df[numeric_cols[:8]].corr()
            fig_corr = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r",
                                  template="plotly_dark", aspect="auto")
            fig_corr.update_layout(
                height=400, margin=dict(l=10, r=10, t=10, b=10),
                paper_bgcolor="rgba(0,0,0,0)"
            )
            st.plotly_chart(fig_corr, use_container_width=True, key="story_corr_heatmap")

        st.divider()

        # --- Key Takeaways ---
        st.markdown("### 🎯 " + ("النقاط الرئيسية" if lang == "ar" else "Key Takeaways"))
        for tk in story.key_takeaways:
            st.markdown(f"- {tk}")

        # --- Recommendations ---
        st.markdown("### 💡 " + ("التوصيات" if lang == "ar" else "Recommendations"))
        for rec in story.recommendations:
            st.success(f"→ {rec}")

        # --- Export ---
        st.divider()
        c_exp1, c_exp2 = st.columns(2)
        with c_exp1:
            md_export = engine.export_story(story, format="markdown")
            st.download_button(
                "📥 Download Markdown" if lang != "ar" else "📥 تحميل Markdown",
                data=md_export, file_name="data_story.md", mime="text/markdown",
                use_container_width=True, key="story_dl_md"
            )
        with c_exp2:
            json_export = engine.export_story(story, format="json")
            st.download_button(
                "📥 Download JSON" if lang != "ar" else "📥 تحميل JSON",
                data=json_export, file_name="data_story.json", mime="application/json",
                use_container_width=True, key="story_dl_json"
            )
    else:
        st.info("Click 'Generate Story' to create an automated data narrative." if lang != "ar"
                else "اضغط 'إنشاء القصة' لإنشاء سرد آلي للبيانات.")
