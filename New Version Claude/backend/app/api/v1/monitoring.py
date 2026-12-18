"""Monitoring endpoints (tech_engineer only)."""
from fastapi import APIRouter, Depends

from app.core.rbac import require_roles
from app.schemas.auth import CurrentUser
from app.services.monitoring_service import health_checks, system_metrics

router = APIRouter(prefix="/monitoring", tags=["monitoring"])


@router.get("/metrics")
def metrics(user: CurrentUser = Depends(require_roles("tech_engineer"))):
    return system_metrics()


@router.get("/health-checks")
def checks(user: CurrentUser = Depends(require_roles("tech_engineer"))):
    return health_checks()