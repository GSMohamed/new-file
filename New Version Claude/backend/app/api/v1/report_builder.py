"""Custom report builder endpoint."""
import io

from fastapi import APIRouter, Body, Depends
from fastapi.responses import StreamingResponse

from app.api.deps import get_current_user
from app.schemas.auth import CurrentUser
from app.services.report_builder_service import build_report

router = APIRouter(prefix="/report-builder", tags=["reports"])


@router.post("/build")
def build(payload: dict = Body(...), user: CurrentUser = Depends(get_current_user)):
    pdf = build_report(payload.get("title", "Custom Report"), payload.get("sections", []))
    return StreamingResponse(io.BytesIO(pdf), media_type="application/pdf",
                             headers={"Content-Disposition": "attachment; filename=custom_report.pdf"})