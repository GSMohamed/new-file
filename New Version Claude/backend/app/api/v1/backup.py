"""Backup endpoints (tech_engineer only)."""
import io

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.core.rbac import require_roles
from app.schemas.auth import CurrentUser
from app.services.backup_service import create_backup, list_backups

router = APIRouter(prefix="/backup", tags=["backup"])


@router.get("/download")
def download(user: CurrentUser = Depends(require_roles("tech_engineer"))):
    data, name = create_backup()
    return StreamingResponse(io.BytesIO(data), media_type="application/zip",
                             headers={"Content-Disposition": f"attachment; filename={name}"})


@router.get("/list")
def backups(user: CurrentUser = Depends(require_roles("tech_engineer"))):
    return list_backups()