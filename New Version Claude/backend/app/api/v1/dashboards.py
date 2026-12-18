"""Dashboard endpoints: generate persona-based chart specs."""
import io

import pandas as pd
from fastapi import APIRouter, Depends, File, UploadFile, Body
from fastapi.responses import Response

from app.api.deps import get_current_user
from app.schemas.auth import CurrentUser
from app.services.dashboard_service import DashboardEngine
from app.services.pdf_export_service import build_executive_pdf

router = APIRouter(prefix="/dashboards", tags=["dashboards"])
_engine = DashboardEngine()


@router.post("/generate")
async def generate(file: UploadFile = File(...), user: CurrentUser = Depends(get_current_user)):
    raw = await file.read()
    name = (file.filename or "").lower()
    df = pd.read_excel(io.BytesIO(raw)) if name.endswith((".xlsx", ".xls")) else pd.read_csv(io.BytesIO(raw))
    return _engine.build(df, persona=user.role, can_view_financial=user.can_view_financial)

@router.post("/export-pdf")
def export_pdf(payload: dict = Body(...), user: CurrentUser = Depends(get_current_user)):
    pdf_bytes = build_executive_pdf(
        title=payload.get("title", "Executive Dashboard Report"),
        summary=payload.get("summary", "Automatically generated data insights report."),
        kpis=payload.get("kpis", []),
        insights=payload.get("insights", [])
    )
    return Response(content=pdf_bytes, media_type="application/pdf", headers={
        "Content-Disposition": 'attachment; filename="dashboard_report.pdf"'
    })