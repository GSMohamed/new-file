"""
PDF Export Module
Generates premium PDF reports for executive summaries.
Uses ReportLab for PDF generation with custom styling.
"""
import io
import os
from datetime import datetime
from typing import Dict, List, Optional, Any
import base64

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch, cm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
    from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
    from reportlab.graphics.shapes import Drawing, Rect, String
    from reportlab.graphics.charts.barcharts import VerticalBarChart
    from reportlab.graphics.charts.piecharts import Pie
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False
    # Mock symbols for class and function definition safety if lib is missing
    class Dummy:
        pass
    class DummyColors:
        @staticmethod
        def HexColor(c): return c
        white = "#ffffff"
        black = "#000000"
    colors = DummyColors()
    A4 = landscape = cm = TA_CENTER = TA_RIGHT = TA_LEFT = None
    SimpleDocTemplate = Paragraph = Spacer = Table = TableStyle = Image = PageBreak = Dummy
    getSampleStyleSheet = lambda: None
    ParagraphStyle = Dummy

import streamlit as st
import pandas as pd


# ============================================
# PREMIUM COLOR PALETTE (Dark Theme)
# ============================================

class PremiumColors:
    """Premium color palette matching the platform's Neon/Dark theme."""
    
    # Primary palette
    BG_PRIMARY = colors.HexColor('#0a0f1a')
    BG_SECONDARY = colors.HexColor('#0f172a')
    BG_CARD = colors.HexColor('#1e293b')
    
    # Text colors
    TEXT_PRIMARY = colors.HexColor('#e2e8f0')
    TEXT_SECONDARY = colors.HexColor('#94a3b8')
    TEXT_MUTED = colors.HexColor('#64748b')
    
    # Accent colors
    NEON_BLUE = colors.HexColor('#3b82f6')
    NEON_CYAN = colors.HexColor('#22d3ee')
    NEON_VIOLET = colors.HexColor('#8b5cf6')
    NEON_PINK = colors.HexColor('#ec4899')
    NEON_GREEN = colors.HexColor('#10b981')
    
    # Status colors
    SUCCESS = colors.HexColor('#10b981')
    WARNING = colors.HexColor('#f59e0b')
    ERROR = colors.HexColor('#ef4444')


# ============================================
# PDF GENERATOR
# ============================================

class PremiumPDFGenerator:
    """Generates premium styled PDF reports."""
    
    def __init__(self):
        self.styles = None
        self._init_styles()
    
    def _init_styles(self):
        """Initialize custom paragraph styles."""
        if not REPORTLAB_AVAILABLE:
            return
        
        self.styles = getSampleStyleSheet()
        
        # Title style
        self.styles.add(ParagraphStyle(
            name='PremiumTitle',
            parent=self.styles['Heading1'],
            fontSize=28,
            textColor=PremiumColors.NEON_BLUE,
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        ))
        
        # Subtitle style
        self.styles.add(ParagraphStyle(
            name='PremiumSubtitle',
            parent=self.styles['Normal'],
            fontSize=14,
            textColor=PremiumColors.TEXT_SECONDARY,
            spaceAfter=20,
            alignment=TA_CENTER
        ))
        
        # Section header
        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading2'],
            fontSize=18,
            textColor=PremiumColors.NEON_VIOLET,
            spaceBefore=20,
            spaceAfter=12,
            fontName='Helvetica-Bold'
        ))
        
        # Body text
        self.styles.add(ParagraphStyle(
            name='BodyText',
            parent=self.styles['Normal'],
            fontSize=11,
            textColor=PremiumColors.TEXT_PRIMARY,
            spaceAfter=8
        ))
        
        # KPI value style
        self.styles.add(ParagraphStyle(
            name='KPIValue',
            parent=self.styles['Normal'],
            fontSize=24,
            textColor=PremiumColors.NEON_CYAN,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        ))
        
        # KPI label style
        self.styles.add(ParagraphStyle(
            name='KPILabel',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=PremiumColors.TEXT_MUTED,
            alignment=TA_CENTER
        ))
    
    def generate_executive_summary(
        self,
        title: str,
        subtitle: str,
        kpis: List[Dict],
        insights: List[str],
        data_summary: Dict,
        trust_score: float = None,
        company_name: str = "Data Decision Engine"
    ) -> bytes:
        """Generate a premium executive summary PDF."""
        
        if not REPORTLAB_AVAILABLE:
            raise ImportError("ReportLab is not installed. Run: pip install reportlab")
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=1*cm,
            leftMargin=1*cm,
            topMargin=1.5*cm,
            bottomMargin=1*cm
        )
        
        story = []
        
        # ========== HEADER ==========
        story.append(Paragraph(title, self.styles['PremiumTitle']))
        story.append(Paragraph(subtitle, self.styles['PremiumSubtitle']))
        story.append(Paragraph(
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} | {company_name}",
            self.styles['PremiumSubtitle']
        ))
        story.append(Spacer(1, 20))
        
        # ========== TRUST SCORE (if available) ==========
        if trust_score is not None:
            story.append(Paragraph("🛡️ Data Integrity Score", self.styles['SectionHeader']))
            
            trust_color = PremiumColors.SUCCESS if trust_score >= 80 else (
                PremiumColors.WARNING if trust_score >= 60 else PremiumColors.ERROR
            )
            
            trust_table = Table(
                [[Paragraph(f"{trust_score:.0f}%", self.styles['KPIValue']),
                  Paragraph("Overall Trust Score", self.styles['KPILabel'])]],
                colWidths=[3*cm, 8*cm]
            )
            trust_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), PremiumColors.BG_CARD),
                ('BOX', (0, 0), (-1, -1), 1, trust_color),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 0), (-1, -1), 15),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 15),
            ]))
            story.append(trust_table)
            story.append(Spacer(1, 20))
        
        # ========== KPI SECTION ==========
        if kpis:
            story.append(Paragraph("📊 Key Performance Indicators", self.styles['SectionHeader']))
            
            # Create KPI grid (4 per row)
            kpi_rows = []
            row = []
            for i, kpi in enumerate(kpis[:12]):  # Max 12 KPIs
                kpi_cell = [
                    Paragraph(str(kpi.get('formatted', kpi.get('value', 'N/A'))), self.styles['KPIValue']),
                    Paragraph(str(kpi.get('name', 'Metric')), self.styles['KPILabel'])
                ]
                row.append(kpi_cell)
                if len(row) == 4:
                    kpi_rows.append(row)
                    row = []
            if row:
                while len(row) < 4:
                    row.append(['', ''])
                kpi_rows.append(row)
            
            if kpi_rows:
                # Flatten for table
                flat_rows = []
                for kpi_row in kpi_rows:
                    value_row = [cell[0] for cell in kpi_row]
                    label_row = [cell[1] for cell in kpi_row]
                    flat_rows.append(value_row)
                    flat_rows.append(label_row)
                
                kpi_table = Table(flat_rows, colWidths=[4.5*cm]*4)
                kpi_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, -1), PremiumColors.BG_CARD),
                    ('GRID', (0, 0), (-1, -1), 0.5, PremiumColors.TEXT_MUTED),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('TOPPADDING', (0, 0), (-1, -1), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
                ]))
                story.append(kpi_table)
            story.append(Spacer(1, 20))
        
        # ========== DATA SUMMARY ==========
        if data_summary:
            story.append(Paragraph("📁 Data Summary", self.styles['SectionHeader']))
            
            summary_data = [
                ["Metric", "Value"],
                ["Total Rows", str(data_summary.get('rows', 'N/A'))],
                ["Total Columns", str(data_summary.get('columns', 'N/A'))],
                ["Numeric Columns", str(data_summary.get('numeric_cols', 'N/A'))],
                ["Categorical Columns", str(data_summary.get('categorical_cols', 'N/A'))],
                ["Missing Values", f"{data_summary.get('missing_pct', 0):.1f}%"],
            ]
            
            summary_table = Table(summary_data, colWidths=[8*cm, 8*cm])
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), PremiumColors.NEON_VIOLET),
                ('BACKGROUND', (0, 1), (-1, -1), PremiumColors.BG_CARD),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('TEXTCOLOR', (0, 1), (-1, -1), PremiumColors.TEXT_PRIMARY),
                ('GRID', (0, 0), (-1, -1), 0.5, PremiumColors.TEXT_MUTED),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ]))
            story.append(summary_table)
            story.append(Spacer(1, 20))
        
        # ========== AI INSIGHTS ==========
        if insights:
            story.append(Paragraph("🤖 AI-Generated Insights", self.styles['SectionHeader']))
            
            for i, insight in enumerate(insights[:5], 1):
                story.append(Paragraph(f"• {insight}", self.styles['BodyText']))
            story.append(Spacer(1, 20))
        
        # ========== FOOTER ==========
        story.append(Spacer(1, 30))
        story.append(Paragraph(
            "© 2026 Data Decision Engine | Autonomous BI Platform",
            self.styles['PremiumSubtitle']
        ))
        
        # Build PDF
        doc.build(story)
        buffer.seek(0)
        return buffer.getvalue()
    
    def generate_quick_summary(self, df: pd.DataFrame, title: str = "Data Report") -> bytes:
        """Generate a quick PDF summary from a DataFrame."""
        
        # Calculate summary stats
        data_summary = {
            'rows': len(df),
            'columns': len(df.columns),
            'numeric_cols': len(df.select_dtypes(include=['number']).columns),
            'categorical_cols': len(df.select_dtypes(include=['object', 'category']).columns),
            'missing_pct': (df.isnull().sum().sum() / df.size * 100) if df.size > 0 else 0
        }
        
        # Generate basic KPIs from numeric columns
        kpis = []
        for col in df.select_dtypes(include=['number']).columns[:8]:
            kpis.append({
                'name': col,
                'value': df[col].sum(),
                'formatted': f"{df[col].sum():,.2f}"
            })
        
        return self.generate_executive_summary(
            title=title,
            subtitle="Automated Data Summary Report",
            kpis=kpis,
            insights=["Report generated automatically from dataset."],
            data_summary=data_summary
        )


# ============================================
# STREAMLIT INTEGRATION
# ============================================

def render_pdf_export_button(
    df: pd.DataFrame,
    kpis: List[Dict] = None,
    insights: List[str] = None,
    trust_score: float = None,
    title: str = "Executive Report",
    button_text: str = "📄 Export PDF Report"
) -> None:
    """Render a PDF export button in Streamlit."""
    
    if not REPORTLAB_AVAILABLE:
        st.warning("⚠️ PDF Export requires ReportLab. Run: `pip install reportlab`")
        return
    
    if st.button(button_text, use_container_width=True, type="primary"):
        with st.spinner("🔄 Generating Premium PDF..."):
            try:
                generator = PremiumPDFGenerator()
                
                # Prepare data summary
                data_summary = {
                    'rows': len(df),
                    'columns': len(df.columns),
                    'numeric_cols': len(df.select_dtypes(include=['number']).columns),
                    'categorical_cols': len(df.select_dtypes(include=['object', 'category']).columns),
                    'missing_pct': (df.isnull().sum().sum() / df.size * 100) if df.size > 0 else 0
                }
                
                # Generate KPIs if not provided
                if not kpis:
                    kpis = []
                    for col in df.select_dtypes(include=['number']).columns[:8]:
                        val = df[col].sum()
                        kpis.append({
                            'name': col,
                            'value': val,
                            'formatted': f"${val:,.2f}" if val > 100 else f"{val:,.2f}"
                        })
                
                # Generate insights if not provided
                if not insights:
                    insights = [
                        f"Dataset contains {len(df):,} records across {len(df.columns)} variables.",
                        f"Data completeness: {100 - data_summary['missing_pct']:.1f}%",
                    ]
                
                pdf_bytes = generator.generate_executive_summary(
                    title=title,
                    subtitle=f"Generated on {datetime.now().strftime('%Y-%m-%d')}",
                    kpis=kpis,
                    insights=insights,
                    data_summary=data_summary,
                    trust_score=trust_score
                )
                
                # Download button
                st.download_button(
                    label="⬇️ Download PDF",
                    data=pdf_bytes,
                    file_name=f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
                
                st.success("✅ PDF generated successfully!")
                
            except Exception as e:
                st.error(f"❌ Error generating PDF: {str(e)}")
