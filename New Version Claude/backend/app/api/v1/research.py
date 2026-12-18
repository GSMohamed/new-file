import io
import pandas as pd
from fastapi import APIRouter, Depends, File, UploadFile, Form

from app.api.deps import get_current_user
from app.schemas.auth import CurrentUser
from app.services.research_lab_service import ResearchLabService

router = APIRouter(prefix="/research", tags=["research"])
_service = ResearchLabService()

@router.post("/run")
async def run_tool(
    tool_name: str = Form(...),
    file: UploadFile = File(...), 
    user: CurrentUser = Depends(get_current_user)
):
    raw = await file.read()
    name = (file.filename or "").lower()
    df = pd.read_excel(io.BytesIO(raw)) if name.endswith((".xlsx", ".xls")) else pd.read_csv(io.BytesIO(raw))
    
    if tool_name == "pca":
        return _service.run_pca(df)
    elif tool_name == "kmeans":
        return _service.run_kmeans(df)
    elif tool_name == "anomaly":
        return _service.run_anomaly_isolation(df)
    else:
        return {"error": "Unknown tool."}
