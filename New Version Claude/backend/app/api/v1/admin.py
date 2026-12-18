"""Admin endpoints: user + tenant management (manager / tech_engineer)."""
from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.rbac import require_roles
from app.core.tenancy import scope_to_tenant
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import CurrentUser
from app.services.auth_service import create_user

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users")
def list_users(user: CurrentUser = Depends(require_roles("manager", "tech_engineer")),
               db: Session = Depends(get_db)):
    # tenant-isolated: only users within the caller's tenant
    caller = db.query(User).filter(User.id == user.id).first()
    q = scope_to_tenant(db.query(User), User, caller.tenant_id)
    return [{"id": u.id, "email": u.email, "display_name": u.display_name, "role": u.role,
             "department": u.department, "team": u.team, "is_active": u.is_active}
            for u in q.all()]


@router.post("/users")
def add_user(payload: dict = Body(...),
             user: CurrentUser = Depends(require_roles("manager", "tech_engineer")),
             db: Session = Depends(get_db)):
    caller = db.query(User).filter(User.id == user.id).first()
    u = create_user(db, payload["email"], payload.get("display_name", ""),
                    payload["password"], payload.get("role", "analyst"))
    u.tenant_id = caller.tenant_id  # inherit caller's tenant
    u.department = payload.get("department")
    u.team = payload.get("team")
    db.commit()
    return {"id": u.id, "email": u.email, "tenant_id": u.tenant_id}


@router.patch("/users/{user_id}")
def update_user(user_id: int, payload: dict = Body(...),
                user: CurrentUser = Depends(require_roles("manager", "tech_engineer")),
                db: Session = Depends(get_db)):
    caller = db.query(User).filter(User.id == user.id).first()
    target = db.query(User).filter(User.id == user_id, User.tenant_id == caller.tenant_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found in your tenant.")
    for field in ("role", "department", "team", "is_active"):
        if field in payload:
            setattr(target, field, payload[field])
    db.commit()
    return {"id": target.id, "updated": True}