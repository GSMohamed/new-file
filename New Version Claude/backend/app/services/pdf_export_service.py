"""Executive PDF report generation (manager feature: pdf_export)."""
import io
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle)


def build_executive_pdf(title: str, summary: str, kpis: list[dict], insights: list[str]) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title=title)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph(title, styles["Title"]))
    story.append(Paragraph(datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"), styles["Normal"]))
    story.append(Spacer(1, 16))
    story.append(Paragraph("Executive Summary", styles["Heading2"]))
    story.append(Paragraph(summary, styles["BodyText"]))
    story.append(Spacer(1, 16))

    if kpis:
        story.append(Paragraph("Key Metrics", styles["Heading2"]))
        data = [["Metric", "Value"]] + [[k.get("label", ""), str(k.get("value", ""))] for k in kpis]
        table = Table(data, hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4c1d95")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f0fb")]),
        ]))
        story.append(table)
        story.append(Spacer(1, 16))

    if insights:
        story.append(Paragraph("AI Insights", styles["Heading2"]))
        for ins in insights:
            story.append(Paragraph(f"• {ins}", styles["BodyText"]))

    doc.build(story)
    return buf.getvalue()