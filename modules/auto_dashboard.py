"""
AI-Powered Dashboard Generator Module
Auto-generate complete dashboards with charts, insights, and recommendations
"""
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class DashboardLayout(Enum):
    """Dashboard layout types."""
    SINGLE_COLUMN = "single"
    TWO_COLUMN = "two_column"
    THREE_COLUMN = "three_column"
    GRID = "grid"
    EXECUTIVE = "executive"


@dataclass
class DashboardComponent:
    """Dashboard component (chart, metric, text)."""
    component_id: str
    component_type: str  # 'chart', 'kpi', 'text', 'table', 'filter'
    title: str
    position: Dict[str, int]  # row, col, row_span, col_span
    config: Dict[str, Any]
    data_source: str
    figure: Optional[Any] = None


@dataclass
class AutoDashboard:
    """Auto-generated dashboard."""
    dashboard_id: str
    title: str
    description: str
    layout: DashboardLayout
    components: List[DashboardComponent]
    insights: List[str]
    recommendations: List[str]
    filters: List[Dict]
    created_at: datetime
    dataset_id: str
    theme: str = "dark"


class DataProfiler:
    """Profile data for dashboard generation."""
    
    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.profile = self._profile_data()
    
    def _profile_data(self) -> Dict[str, Any]:
        """Profile data characteristics."""
        profile = {
            'row_count': len(self.df),
            'column_count': len(self.df.columns),
            'numeric_columns': [],
            'categorical_columns': [],
            'datetime_columns': [],
            'high_cardinality_columns': [],
            'date_range': None,
            'has_time_series': False
        }
        
        for col in self.df.columns:
            dtype = self.df[col].dtype
            unique_count = self.df[col].nunique()
            
            if dtype in ['int64', 'float64']:
                profile['numeric_columns'].append({
                    'name': col,
                    'min': self.df[col].min(),
                    'max': self.df[col].max(),
                    'mean': self.df[col].mean(),
                    'has_negative': (self.df[col] < 0).any()
                })
            
            elif dtype == 'datetime64[ns]':
                profile['datetime_columns'].append(col)
                if profile['date_range'] is None:
                    profile['date_range'] = {
                        'min': self.df[col].min(),
                        'max': self.df[col].max()
                    }
                    profile['has_time_series'] = True
            
            elif dtype == 'object' or dtype.name == 'category':
                if unique_count < 50:
                    profile['categorical_columns'].append({
                        'name': col,
                        'unique_count': unique_count,
                        'top_values': self.df[col].value_counts().head(5).index.tolist()
                    })
                else:
                    profile['high_cardinality_columns'].append(col)
        
        return profile
    
    def suggest_metrics(self) -> List[Dict]:
        """Suggest KPI metrics based on data."""
        metrics = []
        
        # Look for count metrics
        metrics.append({
            'name': 'Total Records',
            'value': self.profile['row_count'],
            'format': 'number'
        })
        
        # Suggest sum metrics for numeric columns that look like amounts
        amount_keywords = ['revenue', 'sales', 'amount', 'total', 'price', 'cost']
        for col_info in self.profile['numeric_columns']:
            col_name = col_info['name'].lower()
            if any(kw in col_name for kw in amount_keywords):
                total = self.df[col_info['name']].sum()
                metrics.append({
                    'name': f"Total {col_info['name']}",
                    'value': total,
                    'format': 'currency' if 'price' in col_name or 'revenue' in col_name else 'number'
                })
        
        # Suggest average metrics
        for col_info in self.profile['numeric_columns'][:2]:
            avg = self.df[col_info['name']].mean()
            metrics.append({
                'name': f"Avg {col_info['name']}",
                'value': avg,
                'format': 'number'
            })
        
        return metrics[:4]  # Max 4 KPIs
    
    def suggest_charts(self) -> List[Dict]:
        """Suggest appropriate charts."""
        charts = []
        
        # Time series chart if datetime available
        if self.profile['has_time_series'] and self.profile['numeric_columns']:
            date_col = self.profile['datetime_columns'][0]
            metric_col = self.profile['numeric_columns'][0]['name']
            
            charts.append({
                'type': 'line',
                'title': f'{metric_col} Over Time',
                'x': date_col,
                'y': metric_col,
                'position': {'row': 0, 'col': 0, 'row_span': 2, 'col_span': 2}
            })
        
        # Bar chart for categorical breakdown
        if self.profile['categorical_columns'] and self.profile['numeric_columns']:
            cat_col = self.profile['categorical_columns'][0]['name']
            metric_col = self.profile['numeric_columns'][0]['name']
            
            charts.append({
                'type': 'bar',
                'title': f'{metric_col} by {cat_col}',
                'x': cat_col,
                'y': metric_col,
                'position': {'row': 0, 'col': 2, 'row_span': 1, 'col_span': 1}
            })
        
        # Distribution chart
        if self.profile['numeric_columns']:
            num_col = self.profile['numeric_columns'][0]['name']
            charts.append({
                'type': 'histogram',
                'title': f'{num_col} Distribution',
                'x': num_col,
                'position': {'row': 1, 'col': 2, 'row_span': 1, 'col_span': 1}
            })
        
        # Pie chart for proportions
        if self.profile['categorical_columns']:
            cat_col = self.profile['categorical_columns'][0]
            if cat_col['unique_count'] <= 10:
                charts.append({
                    'type': 'pie',
                    'title': f'{cat_col["name"]} Breakdown',
                    'names': cat_col['name'],
                    'position': {'row': 2, 'col': 0, 'row_span': 1, 'col_span': 1}
                })
        
        return charts


class DashboardGenerator:
    """Generate complete dashboards automatically."""
    
    def __init__(self):
        self.generated_dashboards: Dict[str, AutoDashboard] = {}
        self.themes = {
            'dark': {
                'bg_color': '#1a1a2e',
                'text_color': '#ffffff',
                'chart_bg': '#16213e',
                'accent': '#4ade80'
            },
            'light': {
                'bg_color': '#ffffff',
                'text_color': '#333333',
                'chart_bg': '#f8f9fa',
                'accent': '#3b82f6'
            }
        }
    
    def generate_dashboard(self, df: pd.DataFrame,
                          dataset_id: str,
                          title: str = None,
                          layout: DashboardLayout = DashboardLayout.TWO_COLUMN,
                          theme: str = "dark") -> AutoDashboard:
        """
        Auto-generate complete dashboard from DataFrame.
        
        Returns:
            AutoDashboard with all components
        """
        # Profile data
        profiler = DataProfiler(df)
        
        # Generate title if not provided
        if not title:
            title = f"Analysis Dashboard - {dataset_id}"
        
        # Suggest components
        suggested_metrics = profiler.suggest_metrics()
        suggested_charts = profiler.suggest_charts()
        
        # Create components
        components = []
        
        # Add KPI components
        for i, metric in enumerate(suggested_metrics):
            component = DashboardComponent(
                component_id=f"kpi_{i}",
                component_type='kpi',
                title=metric['name'],
                position={'row': 0, 'col': i, 'row_span': 1, 'col_span': 1},
                config={
                    'value': metric['value'],
                    'format': metric['format']
                },
                data_source=dataset_id,
                figure=self._create_kpi_card(metric, theme)
            )
            components.append(component)
        
        # Add chart components
        chart_row_start = 1
        for i, chart_config in enumerate(suggested_charts):
            fig = self._create_chart(df, chart_config, theme)
            
            component = DashboardComponent(
                component_id=f"chart_{i}",
                component_type='chart',
                title=chart_config['title'],
                position=chart_config['position'],
                config=chart_config,
                data_source=dataset_id,
                figure=fig
            )
            components.append(component)
        
        # Generate insights
        insights = self._generate_insights(df, profiler.profile)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(df, profiler.profile)
        
        # Create dashboard
        dashboard = AutoDashboard(
            dashboard_id=f"dash_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            title=title,
            description=f"Auto-generated dashboard for {dataset_id}",
            layout=layout,
            components=components,
            insights=insights,
            recommendations=recommendations,
            filters=self._suggest_filters(profiler.profile),
            created_at=datetime.now(),
            dataset_id=dataset_id,
            theme=theme
        )
        
        self.generated_dashboards[dashboard.dashboard_id] = dashboard
        
        return dashboard
    
    def _create_kpi_card(self, metric: Dict, theme: str) -> go.Figure:
        """Create KPI indicator card."""
        theme_config = self.themes.get(theme, self.themes['dark'])
        
        value = metric['value']
        format_str = metric['format']
        
        # Format value
        if format_str == 'currency':
            display_value = f"${value:,.0f}"
        elif format_str == 'percentage':
            display_value = f"{value:.1f}%"
        else:
            display_value = f"{value:,.0f}"
        
        fig = go.Figure(go.Indicator(
            mode="number",
            value=0,  # Placeholder
            number={'font': {'size': 48, 'color': theme_config['accent']},
                   'prefix': display_value if format_str == 'currency' else '',
                   'suffix': ''},
            title={'text': metric['name'], 'font': {'size': 14}},
            domain={'x': [0, 1], 'y': [0, 1]}
        ))
        
        fig.update_layout(
            paper_bgcolor=theme_config['chart_bg'],
            font_color=theme_config['text_color'],
            height=150,
            margin=dict(l=20, r=20, t=50, b=20)
        )
        
        return fig
    
    def _create_chart(self, df: pd.DataFrame,
                     chart_config: Dict, theme: str) -> go.Figure:
        """Create chart based on configuration."""
        theme_config = self.themes.get(theme, self.themes['dark'])
        
        chart_type = chart_config['type']
        
        if chart_type == 'line':
            x_col = chart_config['x']
            y_col = chart_config['y']
            
            # Aggregate if needed
            if df[x_col].dtype == 'datetime64[ns]':
                df_agg = df.groupby(df[x_col].dt.date)[y_col].sum().reset_index()
                fig = px.line(df_agg, x=x_col, y=y_col, title=chart_config['title'])
            else:
                fig = px.line(df, x=x_col, y=y_col, title=chart_config['title'])
        
        elif chart_type == 'bar':
            x_col = chart_config['x']
            y_col = chart_config['y']
            df_agg = df.groupby(x_col)[y_col].sum().reset_index().sort_values(y_col, ascending=False).head(10)
            fig = px.bar(df_agg, x=x_col, y=y_col, title=chart_config['title'])
        
        elif chart_type == 'histogram':
            x_col = chart_config['x']
            fig = px.histogram(df, x=x_col, title=chart_config['title'], nbins=30)
        
        elif chart_type == 'pie':
            names_col = chart_config['names']
            df_counts = df[names_col].value_counts().reset_index()
            df_counts.columns = [names_col, 'count']
            fig = px.pie(df_counts, values='count', names=names_col, title=chart_config['title'])
        
        else:
            fig = go.Figure()
        
        # Apply theme
        fig.update_layout(
            template='plotly_dark' if theme == 'dark' else 'plotly_white',
            paper_bgcolor=theme_config['chart_bg'],
            plot_bgcolor=theme_config['chart_bg'],
            font_color=theme_config['text_color'],
            title_font_size=14
        )
        
        return fig
    
    def _generate_insights(self, df: pd.DataFrame,
                          profile: Dict) -> List[str]:
        """Auto-generate insights from data."""
        insights = []
        
        # Data volume insight
        insights.append(f"Dataset contains {profile['row_count']:,} records with {profile['column_count']} columns.")
        
        # Numeric insights
        for col_info in profile['numeric_columns'][:2]:
            col_name = col_info['name']
            mean_val = col_info['mean']
            insights.append(f"Average {col_name} is {mean_val:,.2f}.")
            
            if col_info['has_negative']:
                negative_pct = (df[col_name] < 0).mean() * 100
                insights.append(f"{negative_pct:.1f}% of {col_name} values are negative.")
        
        # Time series insights
        if profile['has_time_series']:
            insights.append(f"Data spans from {profile['date_range']['min']} to {profile['date_range']['max']}.")
        
        # Categorical insights
        for cat_info in profile['categorical_columns'][:1]:
            top_value = cat_info['top_values'][0] if cat_info['top_values'] else 'N/A'
            top_pct = (df[cat_info['name']] == top_value).mean() * 100
            insights.append(f"'{top_value}' is the most common {cat_info['name']} ({top_pct:.1f}%).")
        
        return insights
    
    def _generate_recommendations(self, df: pd.DataFrame,
                                 profile: Dict) -> List[str]:
        """Generate recommendations based on data."""
        recommendations = []
        
        if profile['has_time_series']:
            recommendations.append("Consider adding time-based filters for period comparison.")
        
        if len(profile['categorical_columns']) > 0:
            recommendations.append("Add drill-down capabilities by categorical dimensions.")
        
        if len(profile['numeric_columns']) > 2:
            recommendations.append("Create correlation matrix to identify relationships between metrics.")
        
        if profile['high_cardinality_columns']:
            recommendations.append("High cardinality columns detected - consider grouping or filtering.")
        
        recommendations.append("Set up automated alerts for key metric thresholds.")
        
        return recommendations
    
    def _suggest_filters(self, profile: Dict) -> List[Dict]:
        """Suggest dashboard filters."""
        filters = []
        
        # Date range filter
        if profile['has_time_series']:
            filters.append({
                'name': 'Date Range',
                'type': 'date_range',
                'column': profile['datetime_columns'][0]
            })
        
        # Categorical filters
        for cat_info in profile['categorical_columns'][:3]:
            filters.append({
                'name': cat_info['name'],
                'type': 'multi_select',
                'column': cat_info['name'],
                'options': cat_info['top_values']
            })
        
        return filters
    
    def export_dashboard(self, dashboard_id: str,
                        format: str = 'html') -> str:
        """Export dashboard to various formats."""
        dashboard = self.generated_dashboards.get(dashboard_id)
        if not dashboard:
            return "Dashboard not found"
        
        if format == 'html':
            return self._export_to_html(dashboard)
        elif format == 'json':
            return self._export_to_json(dashboard)
        else:
            return "Unsupported format"
    
    def _export_to_html(self, dashboard: AutoDashboard) -> str:
        """Export dashboard to HTML."""
        theme = self.themes.get(dashboard.theme, self.themes['dark'])
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{dashboard.title}</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    background: {theme['bg_color']};
                    color: {theme['text_color']};
                    margin: 0;
                    padding: 20px;
                }}
                .header {{
                    text-align: center;
                    margin-bottom: 30px;
                }}
                .kpi-row {{
                    display: flex;
                    justify-content: space-around;
                    margin-bottom: 30px;
                }}
                .kpi-card {{
                    background: {theme['chart_bg']};
                    padding: 20px;
                    border-radius: 10px;
                    text-align: center;
                    min-width: 200px;
                }}
                .chart-grid {{
                    display: grid;
                    grid-template-columns: repeat(3, 1fr);
                    gap: 20px;
                }}
                .insight-box {{
                    background: {theme['chart_bg']};
                    padding: 15px;
                    border-radius: 8px;
                    margin: 10px 0;
                }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>{dashboard.title}</h1>
                <p>{dashboard.description}</p>
            </div>
            <div class="kpi-row">
        """
        
        for component in dashboard.components:
            if component.component_type == 'kpi':
                html += f"""
                <div class="kpi-card">
                    <h3>{component.title}</h3>
                    <p style="font-size: 24px; color: {theme['accent']};">
                        {component.config.get('value', 'N/A')}
                    </p>
                </div>
                """
        
        html += """
            </div>
            <div class="insight-box">
                <h3>Key Insights</h3>
                <ul>
        """
        
        for insight in dashboard.insights:
            html += f"<li>{insight}</li>"
        
        html += """
                </ul>
            </div>
        </body>
        </html>
        """
        
        return html


# Global instance
dashboard_generator = DashboardGenerator()


# Convenience functions
def auto_generate_dashboard(df: pd.DataFrame,
                           dataset_id: str,
                           title: str = None) -> AutoDashboard:
    """Quick function to auto-generate dashboard."""
    return dashboard_generator.generate_dashboard(df, dataset_id, title)


def export_auto_dashboard(dashboard_id: str,
                         format: str = 'html') -> str:
    """Quick function to export dashboard."""
    return dashboard_generator.export_dashboard(dashboard_id, format)


def get_dashboard_summary(dashboard_id: str) -> Dict:
    """Get dashboard summary."""
    dashboard = dashboard_generator.generated_dashboards.get(dashboard_id)
    if not dashboard:
        return {}
    
    return {
        'title': dashboard.title,
        'components': len(dashboard.components),
        'insights': len(dashboard.insights),
        'recommendations': len(dashboard.recommendations)
    }
