"""Custom report builder: assemble sections, then render to PDF."""
import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle)


def build_report(title: str, sections: list[dict]) -> bytes:
    """sections: [{type: 'text'|'kpis'|'table', ...}] in the user's chosen order."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title=title)
    styles = getSampleStyleSheet()
    story = [Paragraph(title, styles["Title"]), Spacer(1, 14)]

    for sec in sections:
        kind = sec.get("type")
        if kind == "text":
            if sec.get("heading"):
                story.append(Paragraph(sec["heading"], styles["Heading2"]))
            story.append(Paragraph(sec.get("body", ""), styles["BodyText"]))
        elif kind == "kpis":
            data = [["Metric", "Value"]] + [[k["label"], str(k["value"])] for k in sec.get("items", [])]
            tbl = Table(data, hAlign="LEFT")
            tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4c1d95")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ]))
            story.append(tbl)
        elif kind == "table":
            rows = sec.get("rows", [])
            if rows:
                header = list(rows[0].keys())
                data = [header] + [[str(r.get(h, "")) for h in header] for r in rows[:50]]
                tbl = Table(data, hAlign="LEFT")
                tbl.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0e9aa7")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                ]))
                story.append(tbl)
        story.append(Spacer(1, 14))

    doc.build(story)
    return buf.getvalue()