"""Project persistence endpoints."""
import json

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.schemas.auth import CurrentUser
from app.services import projects_service

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("")
def my_projects(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = projects_service.list_projects(db, user.id)
    return [{"id": p.id, "name": p.name, "file_name": p.file_name,
             "updated_at": p.updated_at.isoformat()} for p in rows]


@router.post("")
def save(payload: dict = Body(...), user: CurrentUser = Depends(get_current_user),
         db: Session = Depends(get_db)):
    p = projects_service.save_project(
        db, user.id, payload["name"], payload.get("state", {}),
        payload.get("file_name"), payload.get("fingerprint"))
    return {"id": p.id, "name": p.name}


@router.get("/{project_id}")
def load(project_id: int, user: CurrentUser = Depends(get_current_user),
         db: Session = Depends(get_db)):
    p = projects_service.get_project(db, user.id, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found.")
    return {"id": p.id, "name": p.name, "file_name": p.file_name,
            "state": json.loads(p.state_json) if p.state_json else {}}


@router.delete("/{project_id}")
def remove(project_id: int, user: CurrentUser = Depends(get_current_user),
           db: Session = Depends(get_db)):
    if not projects_service.delete_project(db, user.id, project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    return {"deleted": True}