"""Logic auditor endpoint (analyst + student)."""
import io

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.api.deps import get_current_user
from app.schemas.auth import CurrentUser
from app.services.logic_auditor_service import audit

router = APIRouter(prefix="/logic", tags=["logic"])


@router.post("/audit")
async def run_audit(file: UploadFile = File(...), user: CurrentUser = Depends(get_current_user)):
    if "logic_engine" not in user.allowed_pages:
        raise HTTPException(status_code=403, detail="Logic auditor not permitted for your role.")
    raw = await file.read()
    name = (file.filename or "").lower()
    df = pd.read_excel(io.BytesIO(raw)) if name.endswith((".xlsx", ".xls")) else pd.read_csv(io.BytesIO(raw))
    return audit(df)