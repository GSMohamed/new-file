"""Natural-language query endpoint (research lab: ask your data)."""
import io

import pandas as pd
from fastapi import APIRouter, Depends, File, Form, UploadFile

from app.api.deps import get_current_user
from app.schemas.auth import CurrentUser
from app.services.nl2sql_service import NL2SQLEngine

router = APIRouter(prefix="/nl-query", tags=["nl-query"])


@router.post("/ask")
async def ask(
    file: UploadFile = File(...),
    question: str = Form(...),
    user: CurrentUser = Depends(get_current_user),
):
    raw = await file.read()
    name = (file.filename or "").lower()
    df = pd.read_excel(io.BytesIO(raw)) if name.endswith((".xlsx", ".xls")) else pd.read_csv(io.BytesIO(raw))
    engine = NL2SQLEngine()
    engine.load(df)
    return engine.ask(question)