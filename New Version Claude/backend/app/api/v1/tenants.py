"""Tenant management (tech_engineer/admin)."""
from fastapi import APIRouter, Body, Depends
from sqlalchemy.orm import Session

from app.core.rbac import require_feature
from app.db.session import get_db
from app.models.tenant import Tenant
from app.schemas.auth import CurrentUser

router = APIRouter(prefix="/tenants", tags=["tenants"])


@router.get("")
def list_tenants(user: CurrentUser = Depends(require_feature("admin_access")),
                 db: Session = Depends(get_db)):
    return [{"slug": t.slug, "name": t.name, "active": t.is_active} for t in db.query(Tenant).all()]


@router.post("")
def create_tenant(payload: dict = Body(...),
                  user: CurrentUser = Depends(require_feature("admin_access")),
                  db: Session = Depends(get_db)):
    t = Tenant(slug=payload["slug"], name=payload.get("name", payload["slug"]))
    db.add(t); db.commit()
    return {"slug": t.slug, "name": t.name}