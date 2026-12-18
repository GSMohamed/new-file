"""Executive report endpoints (manager only)."""
from fastapi import APIRouter, Body, Depends
from fastapi.responses import StreamingResponse

from app.core.rbac import require_feature
from app.schemas.auth import CurrentUser
from app.services.pdf_export_service import build_executive_pdf

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("/executive-pdf")
def executive_pdf(payload: dict = Body(...), user: CurrentUser = Depends(require_feature("pdf_export"))):
    pdf = build_executive_pdf(
        title=payload.get("title", "Executive Report"),
        summary=payload.get("summary", ""),
        kpis=payload.get("kpis", []),
        insights=payload.get("insights", []),
    )
    import io
    return StreamingResponse(io.BytesIO(pdf), media_type="application/pdf",
                             headers={"Content-Disposition": "attachment; filename=executive_report.pdf"})