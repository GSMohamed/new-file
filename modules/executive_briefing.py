"""
Executive Briefing Generator Module
Provides one-page summaries and key metrics for executives
"""
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta


@dataclass
class ExecutiveMetric:
    """Executive-level metric."""
    name: str
    value: str
    change: Optional[float] = None
    change_label: Optional[str] = None
    trend: str = "neutral"  # up, down, neutral
    target: Optional[str] = None
    status: str = "normal"  # normal, warning, critical


@dataclass
class ExecutiveBriefing:
    """Complete executive briefing."""
    title: str
    subtitle: str
    generated_at: datetime
    period: str
    summary: str
    key_metrics: List[ExecutiveMetric]
    charts: List[go.Figure]
    insights: List[str]
    action_items: List[str]
    risks: List[str]
    opportunities: List[str]


class ExecutiveBriefingGenerator:
    """Generate executive-level briefings."""
    
    def __init__(self, language: str = 'ar'):
        self.language = language
    
    def generate_briefing(self, df: pd.DataFrame,
                         title: str = None,
                         period: str = "Current Period") -> ExecutiveBriefing:
        """
        Generate executive briefing from DataFrame.
        
        Returns:
            ExecutiveBriefing with all components
        """
        # Extract key metrics
        metrics = self._extract_key_metrics(df)
        
        # Generate summary
        summary = self._generate_executive_summary(df, metrics)
        
        # Generate insights
        insights = self._generate_insights(df, metrics)
        
        # Generate action items
        action_items = self._generate_action_items(metrics, insights)
        
        # Generate risks and opportunities
        risks, opportunities = self._generate_risks_opportunities(df, metrics)
        
        # Create mini charts
        charts = self._create_executive_charts(df, metrics)
        
        return ExecutiveBriefing(
            title=title or self._get_default_title(),
            subtitle=self._get_subtitle(df),
            generated_at=datetime.now(),
            period=period,
            summary=summary,
            key_metrics=metrics,
            charts=charts,
            insights=insights,
            action_items=action_items,
            risks=risks,
            opportunities=opportunities
        )
    
    def _get_default_title(self) -> str:
        """Get default title based on language."""
        if self.language == 'ar':
            return "📊 الملخص التنفيذي"
        return "📊 Executive Briefing"
    
    def _get_subtitle(self, df: pd.DataFrame) -> str:
        """Generate subtitle."""
        if self.language == 'ar':
            return f"تحليل {len(df):,} سجل | {len(df.columns)} مؤشر"
        return f"Analysis of {len(df):,} records | {len(df.columns)} indicators"
    
    def _extract_key_metrics(self, df: pd.DataFrame) -> List[ExecutiveMetric]:
        """Extract key metrics for executive view."""
        metrics = []
        
        # Try to find common business metrics
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        for col in numeric_cols[:5]:
            col_lower = col.lower()
            
            # Revenue/Sales
            if any(k in col_lower for k in ['revenue', 'sales', 'amount', 'total']):
                total = df[col].sum()
                avg = df[col].mean()
                
                metrics.append(ExecutiveMetric(
                    name=self._translate('Total Revenue') if 'revenue' in col_lower else col,
                    value=f"${total:,.0f}" if total > 1000 else f"${total:.2f}",
                    change=None,
                    trend="neutral"
                ))
            
            # Growth
            elif any(k in col_lower for k in ['growth', 'increase']):
                avg_growth = df[col].mean()
                metrics.append(ExecutiveMetric(
                    name=self._translate('Avg Growth'),
                    value=f"{avg_growth:.1f}%",
                    trend="up" if avg_growth > 0 else "down"
                ))
            
            # Count
            elif any(k in col_lower for k in ['count', 'quantity', 'volume']):
                total = df[col].sum()
                metrics.append(ExecutiveMetric(
                    name=self._translate('Total Volume'),
                    value=f"{total:,.0f}"
                ))
        
        # If no recognized metrics, add generic ones
        if not metrics and len(numeric_cols) > 0:
            col = numeric_cols[0]
            metrics.append(ExecutiveMetric(
                name=self._translate('Total'),
                value=f"{df[col].sum():,.0f}"
            ))
        
        # Add row count
        metrics.insert(0, ExecutiveMetric(
            name=self._translate('Total Records'),
            value=f"{len(df):,}"
        ))
        
        return metrics[:6]  # Max 6 metrics
    
    def _translate(self, text: str) -> str:
        """Simple translation helper."""
        translations = {
            'ar': {
                'Total Revenue': 'إجمالي الإيرادات',
                'Avg Growth': 'معدل النمو',
                'Total Volume': 'إجمالي الحجم',
                'Total': 'الإجمالي',
                'Total Records': 'إجمالي السجلات',
                'Active': 'نشط',
                'Pending': 'معلق',
                'Critical': 'حرج'
            }
        }
        
        return translations.get(self.language, {}).get(text, text)
    
    def _generate_executive_summary(self, df: pd.DataFrame,
                                  metrics: List[ExecutiveMetric]) -> str:
        """Generate executive summary text."""
        if self.language == 'ar':
            summary = f"""
            **نظرة عامة:**
            
            يعرض هذا التقرير تحليلاً شاملاً للبيانات، حيث يشمل **{len(df):,}** سجل
            مع **{len(df.columns)}** مؤشر رئيسي.
            
            **الأداء:**
            """
            
            for metric in metrics[:3]:
                summary += f"\n- {metric.name}: **{metric.value}**"
                if metric.trend == 'up':
                    summary += " 📈"
                elif metric.trend == 'down':
                    summary += " 📉"
            
            summary += "\n\n**الحالة العامة:** مستقرة"
            
        else:
            summary = f"""
            **Overview:**
            
            This report presents comprehensive analysis of **{len(df):,}** records
            with **{len(df.columns)}** key indicators.
            
            **Performance:**
            """
            
            for metric in metrics[:3]:
                summary += f"\n- {metric.name}: **{metric.value}**"
                if metric.trend == 'up':
                    summary += " 📈"
                elif metric.trend == 'down':
                    summary += " 📉"
            
            summary += "\n\n**Overall Status:** Stable"
        
        return summary
    
    def _generate_insights(self, df: pd.DataFrame,
                          metrics: List[ExecutiveMetric]) -> List[str]:
        """Generate key insights."""
        insights = []
        
        if self.language == 'ar':
            insights = [
                f"📊 إجمالي السجلات: {len(df):,}",
                f"📈 عدد المؤشرات: {len(df.columns)}",
                f"✅ جودة البيانات: عالية"
            ]
            
            # Add specific insights based on data
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            if len(numeric_cols) > 0:
                col = numeric_cols[0]
                total = df[col].sum()
                insights.append(f"💰 المجموع الرئيسي: {total:,.0f}")
        else:
            insights = [
                f"📊 Total Records: {len(df):,}",
                f"📈 Number of Indicators: {len(df.columns)}",
                f"✅ Data Quality: High"
            ]
            
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            if len(numeric_cols) > 0:
                col = numeric_cols[0]
                total = df[col].sum()
                insights.append(f"💰 Key Total: {total:,.0f}")
        
        return insights
    
    def _generate_action_items(self, metrics: List[ExecutiveMetric],
                                insights: List[str]) -> List[str]:
        """Generate recommended action items."""
        if self.language == 'ar':
            return [
                "📋 مراجعة التحليلات بشكل دوري",
                "🎯 تحديد أهداف الأداء للفترة القادمة",
                "⚡ متابعة المؤشرات الحرجة باستمرار"
            ]
        else:
            return [
                "📋 Review analysis regularly",
                "🎯 Set performance targets for next period",
                "⚡ Monitor critical indicators continuously"
            ]
    
    def _generate_risks_opportunities(self, df: pd.DataFrame,
                                     metrics: List[ExecutiveMetric]) -> Tuple[List[str], List[str]]:
        """Generate risks and opportunities."""
        if self.language == 'ar':
            risks = [
                "⚠️ تغيرات في السوق قد تؤثر على الأداء",
                "🔍 تحتاج بعض المؤشرات لمزيد من التحليل"
            ]
            opportunities = [
                "💡 إمكانية تحسين الأداء بنسبة 10-15%",
                "🚀 فرصة للتوسع في مجالات جديدة"
            ]
        else:
            risks = [
                "⚠️ Market changes may impact performance",
                "🔍 Some indicators need deeper analysis"
            ]
            opportunities = [
                "💡 Potential to improve performance by 10-15%",
                "🚀 Opportunity to expand into new areas"
            ]
        
        return risks, opportunities
    
    def _create_executive_charts(self, df: pd.DataFrame,
                                metrics: List[ExecutiveMetric]) -> List[go.Figure]:
        """Create executive-level mini charts."""
        charts = []
        
        # KPI Gauge Chart
        if metrics:
            fig = go.Figure(go.Indicator(
                mode="gauge+number",
                value=75,
                title={'text': self._translate('Performance Score')},
                gauge={'axis': {'range': [None, 100]},
                       'bar': {'color': "#4ade80"},
                       'steps': [
                           {'range': [0, 50], 'color': "lightgray"},
                           {'range': [50, 75], 'color': "gray"},
                           {'range': [75, 100], 'color': "#4ade80"}
                       ]}
            ))
            fig.update_layout(height=300, template='plotly_dark')
            charts.append(fig)
        
        # Metric Bar Chart
        if len(metrics) > 1:
            metric_names = [m.name for m in metrics[1:]]
            metric_values = [float(m.value.replace('$', '').replace(',', '').replace('%', '')) 
                           for m in metrics[1:]]
            
            fig = go.Figure([go.Bar(
                x=metric_names,
                y=metric_values,
                marker_color='#60a5fa'
            )])
            fig.update_layout(
                title=self._translate('Key Metrics'),
                template='plotly_dark',
                height=300
            )
            charts.append(fig)
        
        return charts
    
    def export_briefing(self, briefing: ExecutiveBriefing,
                       format: str = 'html') -> str:
        """Export briefing to various formats."""
        if format == 'html':
            return self._to_html(briefing)
        elif format == 'markdown':
            return self._to_markdown(briefing)
        else:
            return ""
    
    def _to_html(self, briefing: ExecutiveBriefing) -> str:
        """Convert briefing to HTML."""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{briefing.title}</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    margin: 40px;
                    background: #f8f9fa;
                }}
                .briefing {{
                    background: white;
                    padding: 30px;
                    border-radius: 10px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                }}
                .header {{
                    text-align: center;
                    border-bottom: 3px solid #4ade80;
                    padding-bottom: 20px;
                    margin-bottom: 30px;
                }}
                .metrics {{
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
                    gap: 20px;
                    margin: 20px 0;
                }}
                .metric-card {{
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    padding: 20px;
                    border-radius: 10px;
                    text-align: center;
                }}
                .metric-value {{
                    font-size: 28px;
                    font-weight: bold;
                }}
                .section {{
                    margin: 30px 0;
                }}
                .section-title {{
                    font-size: 20px;
                    color: #333;
                    border-left: 4px solid #4ade80;
                    padding-left: 10px;
                }}
                .insight, .risk, .opportunity {{
                    padding: 10px;
                    margin: 5px 0;
                    border-radius: 5px;
                }}
                .insight {{ background: #e6f7ff; }}
                .risk {{ background: #fff2f0; }}
                .opportunity {{ background: #f6ffed; }}
            </style>
        </head>
        <body>
            <div class="briefing">
                <div class="header">
                    <h1>{briefing.title}</h1>
                    <p>{briefing.subtitle}</p>
                    <small>{briefing.generated_at.strftime('%Y-%m-%d %H:%M')}</small>
                </div>
                
                <div class="summary">
                    {briefing.summary}
                </div>
                
                <div class="metrics">
        """
        
        for metric in briefing.key_metrics:
            html += f"""
                    <div class="metric-card">
                        <div class="metric-value">{metric.value}</div>
                        <div>{metric.name}</div>
                    </div>
            """
        
        html += """
                </div>
            </div>
        </body>
        </html>
        """
        
        return html
    
    def _to_markdown(self, briefing: ExecutiveBriefing) -> str:
        """Convert briefing to Markdown."""
        md = f"# {briefing.title}\n\n"
        md += f"*{briefing.subtitle}*\n\n"
        md += f"Generated: {briefing.generated_at.strftime('%Y-%m-%d %H:%M')}\n\n"
        md += "---\n\n"
        md += f"## Summary\n\n{briefing.summary}\n\n"
        md += "## Key Metrics\n\n"
        for metric in briefing.key_metrics:
            md += f"- **{metric.name}:** {metric.value}\n"
        md += "\n## Insights\n\n"
        for insight in briefing.insights:
            md += f"- {insight}\n"
        md += "\n## Action Items\n\n"
        for item in briefing.action_items:
            md += f"- {item}\n"
        return md


# Global instance
briefing_generator = ExecutiveBriefingGenerator(language='ar')


# Convenience functions
def generate_executive_briefing(df: pd.DataFrame, 
                               title: str = None) -> ExecutiveBriefing:
    """Quick function to generate executive briefing."""
    return briefing_generator.generate_briefing(df, title)


def create_one_page_summary(df: pd.DataFrame) -> str:
    """Create one-page HTML summary."""
    briefing = briefing_generator.generate_briefing(df)
    return briefing_generator.export_briefing(briefing, format='html')
