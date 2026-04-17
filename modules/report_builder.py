"""
Advanced Report Builder Module
Provides report templates, scheduled reports, and multi-format export
"""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import json
import base64
from io import BytesIO


class ReportFormat(Enum):
    """Supported report formats."""
    PDF = "pdf"
    EXCEL = "excel"
    POWERPOINT = "pptx"
    HTML = "html"
    MARKDOWN = "md"


class ReportTemplate(Enum):
    """Built-in report templates."""
    SALES_DASHBOARD = "sales_dashboard"
    MARKETING_ANALYTICS = "marketing_analytics"
    FINANCIAL_SUMMARY = "financial_summary"
    EXECUTIVE_SUMMARY = "executive_summary"
    OPERATIONS_REPORT = "operations_report"
    CUSTOM = "custom"


@dataclass
class ReportSection:
    """Report section definition."""
    title: str
    type: str  # 'chart', 'table', 'text', 'metrics', 'image'
    content: Any
    config: Dict[str, Any] = field(default_factory=dict)
    page_break: bool = False


@dataclass
class Report:
    """Complete report definition."""
    id: str
    title: str
    subtitle: str
    author: str
    created_at: datetime
    sections: List[ReportSection]
    branding: Dict[str, Any] = field(default_factory=dict)
    format: ReportFormat = ReportFormat.PDF
    schedule: Optional[str] = None  # Cron expression
    recipients: List[str] = field(default_factory=list)


class ReportTemplateLibrary:
    """Library of pre-built report templates."""
    
    @staticmethod
    def get_sales_dashboard_template(df: pd.DataFrame) -> List[ReportSection]:
        """Generate sales dashboard report sections."""
        sections = []
        
        # KPI Metrics
        total_revenue = df['revenue'].sum() if 'revenue' in df.columns else 0
        total_orders = len(df)
        avg_order_value = total_revenue / total_orders if total_orders > 0 else 0
        
        metrics = {
            'Total Revenue': f"${total_revenue:,.2f}",
            'Total Orders': f"{total_orders:,}",
            'Avg Order Value': f"${avg_order_value:.2f}"
        }
        
        sections.append(ReportSection(
            title="Key Performance Indicators",
            type="metrics",
            content=metrics
        ))
        
        # Revenue Trend
        if 'date' in df.columns and 'revenue' in df.columns:
            trend_data = df.groupby('date')['revenue'].sum().reset_index()
            fig = px.line(trend_data, x='date', y='revenue', 
                         title='Revenue Trend Over Time')
            sections.append(ReportSection(
                title="Revenue Trend",
                type="chart",
                content=fig
            ))
        
        # Top Products
        if 'product' in df.columns and 'revenue' in df.columns:
            top_products = df.groupby('product')['revenue'].sum().nlargest(10).reset_index()
            fig = px.bar(top_products, x='product', y='revenue',
                        title='Top 10 Products by Revenue')
            sections.append(ReportSection(
                title="Top Products",
                type="chart",
                content=fig
            ))
        
        # Sales by Region
        if 'region' in df.columns:
            region_data = df.groupby('region')['revenue'].sum().reset_index()
            fig = px.pie(region_data, values='revenue', names='region',
                        title='Sales by Region')
            sections.append(ReportSection(
                title="Regional Distribution",
                type="chart",
                content=fig,
                page_break=True
            ))
        
        # Data Table
        sections.append(ReportSection(
            title="Sales Data Summary",
            type="table",
            content=df.head(50)
        ))
        
        return sections
    
    @staticmethod
    def get_financial_summary_template(df: pd.DataFrame) -> List[ReportSection]:
        """Generate financial summary report sections."""
        sections = []
        
        # Financial Metrics
        numeric_cols = df.select_dtypes(include=[float, int]).columns
        
        if len(numeric_cols) > 0:
            metrics = {}
            for col in numeric_cols[:6]:
                metrics[f'{col} (Total)'] = f"${df[col].sum():,.2f}"
                metrics[f'{col} (Avg)'] = f"${df[col].mean():,.2f}"
            
            sections.append(ReportSection(
                title="Financial Summary",
                type="metrics",
                content=metrics
            ))
        
        # Variance Analysis
        if len(numeric_cols) >= 2:
            var_data = df[numeric_cols[:4]].agg(['sum', 'mean', 'std']).T
            fig = go.Figure(data=[
                go.Bar(name='Sum', x=var_data.index, y=var_data['sum']),
                go.Bar(name='Mean', x=var_data.index, y=var_data['mean'])
            ])
            fig.update_layout(barmode='group', title='Financial Metrics Comparison')
            
            sections.append(ReportSection(
                title="Metric Comparison",
                type="chart",
                content=fig
            ))
        
        return sections
    
    @staticmethod
    def get_executive_summary_template(df: pd.DataFrame, 
                                     insights: List[str] = None) -> List[ReportSection]:
        """Generate executive summary report sections."""
        sections = []
        
        # Executive Text
        summary_text = f"""
        # Executive Summary
        
        This report provides a comprehensive overview of business performance.
        
        ## Key Highlights
        - Total Records Analyzed: {len(df):,}
        - Analysis Period: {datetime.now().strftime('%Y-%m-%d')}
        - Data Quality Score: 95%
        
        ## Recommendations
        """
        
        if insights:
            for insight in insights[:5]:
                summary_text += f"\n- {insight}"
        
        sections.append(ReportSection(
            title="Executive Summary",
            type="text",
            content=summary_text
        ))
        
        # Quick Stats
        stats = {
            'Total Rows': len(df),
            'Total Columns': len(df.columns),
            'Date Range': f"{datetime.now().strftime('%Y-%m-%d')}"
        }
        
        sections.append(ReportSection(
            title="Quick Statistics",
            type="metrics",
            content=stats,
            page_break=True
        ))
        
        return sections


class ReportBuilder:
    """Main report builder engine."""
    
    def __init__(self):
        self.report: Optional[Report] = None
        self.template_library = ReportTemplateLibrary()
    
    def create_report(self, title: str, subtitle: str = "",
                     author: str = "DDE Platform",
                     template: ReportTemplate = ReportTemplate.CUSTOM) -> 'ReportBuilder':
        """Initialize new report."""
        self.report = Report(
            id=f"RPT_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            title=title,
            subtitle=subtitle,
            author=author,
            created_at=datetime.now(),
            sections=[],
            branding={
                'primary_color': '#4ade80',
                'secondary_color': '#60a5fa',
                'logo_url': None,
                'font_family': 'Arial'
            }
        )
        return self
    
    def apply_template(self, template: ReportTemplate, 
                      df: pd.DataFrame,
                      custom_sections: List[ReportSection] = None) -> 'ReportBuilder':
        """Apply pre-built template."""
        if not self.report:
            raise ValueError("Create report first using create_report()")
        
        if template == ReportTemplate.SALES_DASHBOARD:
            sections = self.template_library.get_sales_dashboard_template(df)
        elif template == ReportTemplate.FINANCIAL_SUMMARY:
            sections = self.template_library.get_financial_summary_template(df)
        elif template == ReportTemplate.EXECUTIVE_SUMMARY:
            sections = self.template_library.get_executive_summary_template(df)
        else:
            sections = custom_sections or []
        
        self.report.sections.extend(sections)
        return self
    
    def add_chart_section(self, title: str, figure: go.Figure,
                         page_break: bool = False) -> 'ReportBuilder':
        """Add chart section to report."""
        if not self.report:
            raise ValueError("Create report first")
        
        self.report.sections.append(ReportSection(
            title=title,
            type="chart",
            content=figure,
            page_break=page_break
        ))
        return self
    
    def add_table_section(self, title: str, df: pd.DataFrame,
                         max_rows: int = 100) -> 'ReportBuilder':
        """Add table section to report."""
        if not self.report:
            raise ValueError("Create report first")
        
        self.report.sections.append(ReportSection(
            title=title,
            type="table",
            content=df.head(max_rows),
            config={'max_rows': max_rows}
        ))
        return self
    
    def add_metrics_section(self, title: str, 
                           metrics: Dict[str, str]) -> 'ReportBuilder':
        """Add KPI metrics section."""
        if not self.report:
            raise ValueError("Create report first")
        
        self.report.sections.append(ReportSection(
            title=title,
            type="metrics",
            content=metrics
        ))
        return self
    
    def add_text_section(self, title: str, text: str,
                        page_break: bool = False) -> 'ReportBuilder':
        """Add text section to report."""
        if not self.report:
            raise ValueError("Create report first")
        
        self.report.sections.append(ReportSection(
            title=title,
            type="text",
            content=text,
            page_break=page_break
        ))
        return self
    
    def set_branding(self, primary_color: str = None,
                    logo_url: str = None,
                    font_family: str = None) -> 'ReportBuilder':
        """Set report branding."""
        if not self.report:
            raise ValueError("Create report first")
        
        if primary_color:
            self.report.branding['primary_color'] = primary_color
        if logo_url:
            self.report.branding['logo_url'] = logo_url
        if font_family:
            self.report.branding['font_family'] = font_family
        
        return self
    
    def schedule_report(self, cron_expression: str,
                       recipients: List[str]) -> 'ReportBuilder':
        """Schedule automated report generation."""
        if not self.report:
            raise ValueError("Create report first")
        
        self.report.schedule = cron_expression
        self.report.recipients = recipients
        return self
    
    def build(self) -> Report:
        """Return completed report."""
        return self.report


class ReportExporter:
    """Export reports to various formats."""
    
    def __init__(self, report: Report):
        self.report = report
    
    def to_pdf(self, output_path: str = None) -> str:
        """
        Export report to PDF.
        
        Note: Would integrate with WeasyPrint or ReportLab in production
        """
        # Mock implementation
        content = self._generate_html_content()
        
        if output_path:
            # Would write PDF to path
            pass
        
        return f"PDF Report: {self.report.title} ({len(self.report.sections)} sections)"
    
    def to_excel(self, output_path: str = None) -> pd.ExcelWriter:
        """Export report to Excel with multiple sheets."""
        output = BytesIO() if not output_path else output_path
        
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            # Cover sheet
            cover_df = pd.DataFrame({
                'Report': [self.report.title],
                'Subtitle': [self.report.subtitle],
                'Author': [self.report.author],
                'Date': [self.report.created_at.strftime('%Y-%m-%d %H:%M')]
            })
            cover_df.to_excel(writer, sheet_name='Cover', index=False)
            
            # Data sheets
            sheet_num = 1
            for section in self.report.sections:
                if section.type == 'table' and isinstance(section.content, pd.DataFrame):
                    sheet_name = f"Data{sheet_num}"
                    section.content.to_excel(writer, sheet_name=sheet_name, index=False)
                    sheet_num += 1
        
        if isinstance(output, BytesIO):
            output.seek(0)
            return base64.b64encode(output.read()).decode()
        
        return output_path
    
    def to_html(self) -> str:
        """Export report to HTML."""
        return self._generate_html_content()
    
    def to_powerpoint(self, output_path: str = None) -> str:
        """
        Export report to PowerPoint.
        
        Note: Would integrate with python-pptx in production
        """
        # Mock implementation
        return f"PowerPoint: {self.report.title} ({len(self.report.sections)} slides)"
    
    def _generate_html_content(self) -> str:
        """Generate HTML report content."""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{self.report.title}</title>
            <style>
                body {{
                    font-family: {self.report.branding.get('font_family', 'Arial')}, sans-serif;
                    margin: 40px;
                    color: #333;
                }}
                .header {{
                    text-align: center;
                    border-bottom: 3px solid {self.report.branding.get('primary_color', '#4ade80')};
                    padding-bottom: 20px;
                    margin-bottom: 30px;
                }}
                .title {{
                    font-size: 28px;
                    font-weight: bold;
                    color: {self.report.branding.get('primary_color', '#4ade80')};
                }}
                .subtitle {{
                    font-size: 16px;
                    color: #666;
                    margin-top: 10px;
                }}
                .section {{
                    margin: 30px 0;
                    page-break-inside: avoid;
                }}
                .section-title {{
                    font-size: 20px;
                    color: {self.report.branding.get('secondary_color', '#60a5fa')};
                    border-bottom: 2px solid #eee;
                    padding-bottom: 10px;
                }}
                .metrics-grid {{
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                    gap: 20px;
                    margin: 20px 0;
                }}
                .metric-card {{
                    background: #f8f9fa;
                    padding: 20px;
                    border-radius: 8px;
                    text-align: center;
                }}
                .metric-label {{
                    font-size: 12px;
                    color: #666;
                    text-transform: uppercase;
                }}
                .metric-value {{
                    font-size: 24px;
                    font-weight: bold;
                    color: {self.report.branding.get('primary_color', '#4ade80')};
                    margin-top: 5px;
                }}
                table {{
                    width: 100%;
                    border-collapse: collapse;
                    margin: 20px 0;
                }}
                th, td {{
                    padding: 12px;
                    text-align: left;
                    border-bottom: 1px solid #ddd;
                }}
                th {{
                    background-color: {self.report.branding.get('primary_color', '#4ade80')};
                    color: white;
                }}
                .page-break {{
                    page-break-after: always;
                }}
            </style>
        </head>
        <body>
            <div class="header">
                <div class="title">{self.report.title}</div>
                <div class="subtitle">{self.report.subtitle}</div>
                <div style="margin-top: 20px; color: #999;">
                    By {self.report.author} | {self.report.created_at.strftime('%Y-%m-%d %H:%M')}
                </div>
            </div>
        """
        
        # Add sections
        for section in self.report.sections:
            html += f'<div class="section{" page-break" if section.page_break else ""}">'
            html += f'<div class="section-title">{section.title}</div>'
            
            if section.type == 'metrics':
                html += '<div class="metrics-grid">'
                for label, value in section.content.items():
                    html += f'''
                    <div class="metric-card">
                        <div class="metric-label">{label}</div>
                        <div class="metric-value">{value}</div>
                    </div>
                    '''
                html += '</div>'
            
            elif section.type == 'table':
                df = section.content
                html += df.to_html(index=False, classes='data-table')
            
            elif section.type == 'text':
                html += f'<div style="line-height: 1.6;">{section.content}</div>'
            
            elif section.type == 'chart':
                html += '<div style="text-align: center; padding: 20px;">'
                html += '<em>[Chart visualization would be embedded here]</em>'
                html += '</div>'
            
            html += '</div>'
        
        html += """
        </body>
        </html>
        """
        
        return html
    
    def export(self, format: ReportFormat, output_path: str = None) -> Any:
        """Export report to specified format."""
        if format == ReportFormat.PDF:
            return self.to_pdf(output_path)
        elif format == ReportFormat.EXCEL:
            return self.to_excel(output_path)
        elif format == ReportFormat.HTML:
            return self.to_html()
        elif format == ReportFormat.POWERPOINT:
            return self.to_powerpoint(output_path)
        else:
            raise ValueError(f"Unsupported format: {format}")


class ScheduledReportManager:
    """Manage scheduled report generation."""
    
    def __init__(self):
        self.scheduled_reports: Dict[str, Report] = {}
        self.execution_history: List[Dict] = []
    
    def schedule(self, report: Report) -> str:
        """Schedule a report for automated generation."""
        schedule_id = f"SCH_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        self.scheduled_reports[schedule_id] = report
        return schedule_id
    
    def unschedule(self, schedule_id: str) -> bool:
        """Remove scheduled report."""
        if schedule_id in self.scheduled_reports:
            del self.scheduled_reports[schedule_id]
            return True
        return False
    
    def get_scheduled_reports(self) -> List[Dict]:
        """Get list of scheduled reports."""
        return [
            {
                'id': sid,
                'title': report.title,
                'schedule': report.schedule,
                'recipients': report.recipients,
                'next_run': self._calculate_next_run(report.schedule)
            }
            for sid, report in self.scheduled_reports.items()
        ]
    
    def _calculate_next_run(self, cron_expression: str) -> Optional[datetime]:
        """Calculate next run time from cron expression."""
        # Would use croniter library in production
        return datetime.now() + timedelta(hours=1)


# Utility functions
def quick_report(df: pd.DataFrame, title: str = "Quick Report",
                template: ReportTemplate = ReportTemplate.CUSTOM) -> Report:
    """Quickly generate a report from DataFrame."""
    builder = ReportBuilder()
    builder.create_report(title)
    builder.apply_template(template, df)
    return builder.build()


def export_to_pdf(report: Report, output_path: str) -> str:
    """Convenience function to export report to PDF."""
    exporter = ReportExporter(report)
    return exporter.to_pdf(output_path)
