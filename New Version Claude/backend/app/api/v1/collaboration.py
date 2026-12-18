"""Collaboration endpoints (comments). Feature-gated: view_comments / add_comments."""
from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.rbac import has_feature
from app.db.session import get_db
from app.schemas.auth import CurrentUser
from app.services import collaboration_service as svc

router = APIRouter(prefix="/collaboration", tags=["collaboration"])


@router.get("/comments/{chart_key}")
def list_comments(chart_key: str, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    if not has_feature(user.role, "view_comments"):
        raise HTTPException(status_code=403, detail="Comments not permitted for your role.")
    return [{"id": c.id, "author": c.author_name, "text": c.comment_text,
             "time": c.created_at.isoformat()} for c in svc.list_comments(db, chart_key)]


@router.post("/comments")
def add_comment(payload: dict = Body(...), user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    if not has_feature(user.role, "add_comments"):
        raise HTTPException(status_code=403, detail="You cannot add comments with your role.")
    c = svc.add_comment(db, user.id, user.display_name, payload["chart_key"], payload["text"])
    return {"id": c.id, "time": c.created_at.isoformat()}


@router.delete("/comments/{comment_id}")
def delete_comment(comment_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    if not svc.delete_comment(db, user.id, comment_id):
        raise HTTPException(status_code=404, detail="Comment not found.")
    return {"deleted": True}