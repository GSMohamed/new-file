"""External data source endpoints (Drive / SQL Server / Web / PDF)."""
from fastapi import APIRouter, Body, Depends, File, HTTPException, UploadFile

from app.core.rbac import require_feature
from app.schemas.auth import CurrentUser
from app.services.connectors_service import get_connector

router = APIRouter(prefix="/connectors", tags=["connectors"])


def _preview(df):
    return {"rows": len(df), "columns": df.shape[1],
            "preview": df.head(20).fillna("").astype(str).to_dict(orient="records")}


@router.post("/drive")
def from_drive(url: str = Body(..., embed=True), user: CurrentUser = Depends(require_feature("edit_mode"))):
    try:
        return _preview(get_connector("google_drive").fetch(url))
    except (ValueError, RuntimeError) as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/sql")
def from_sql(payload: dict = Body(...), user: CurrentUser = Depends(require_feature("edit_mode"))):
    try:
        df = get_connector("sql_server").fetch(
            payload["server"], payload["database"], payload["query"],
            payload.get("username"), payload.get("password"))
        return _preview(df)
    except (ValueError, RuntimeError, KeyError) as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/web")
def from_web(url: str = Body(..., embed=True), user: CurrentUser = Depends(require_feature("edit_mode"))):
    try:
        return _preview(get_connector("web").fetch(url))
    except (ValueError, RuntimeError) as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/pdf")
async def from_pdf(file: UploadFile = File(...), user: CurrentUser = Depends(require_feature("edit_mode"))):
    try:
        return _preview(get_connector("pdf").fetch(await file.read()))
    except (ValueError, RuntimeError) as e:
        raise HTTPException(status_code=400, detail=str(e))