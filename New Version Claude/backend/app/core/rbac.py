"""Role-based access control. Mirrors legacy auth.py ROLE_PERMISSIONS."""
from fastapi import Depends, HTTPException, status

from app.api.deps import get_current_user
from app.schemas.auth import CurrentUser

ROLE_PERMISSIONS: dict[str, dict] = {
    "admin": {
        "pages": ["data_lab", "logic_engine", "insights_hub", "semantic", "forecasting", "command_center", "research_lab", "settings"],
        "features": ["admin_access", "pdf_export", "trust_audit", "view_comments", "edit_mode", "training_lab", "rule_management", "sandbox"],
        "description": "System Administrator",
    },
    "manager": {
        "pages": ["insights_hub", "forecasting", "research_lab", "settings"],
        "features": ["pdf_export", "trust_audit", "view_comments"],
        "description": "Executive dashboard access with strategic insights",
    },
    "tech_engineer": {
        "pages": ["data_lab", "command_center", "forecasting", "research_lab", "settings"],
        "features": ["admin_access", "training_lab", "rule_management"],
        "description": "System Architect & AI Trainer",
    },
    "analyst": {
        "pages": ["data_lab", "logic_engine", "insights_hub", "forecasting", "research_lab", "settings"],
        "features": ["edit_mode", "correlation_maps", "add_comments", "view_comments"],
        "description": "Full analytical suite with data manipulation",
    },
    "employee": {
        "pages": ["insights_hub", "research_lab", "settings"],
        "features": ["view_comments"],
        "description": "Operational dashboard with masked financial data",
    },
    "student": {
        "pages": ["data_lab", "logic_engine", "forecasting", "research_lab", "settings"],
        "features": ["edit_mode", "simulation", "why_log", "portfolio", "sandbox"],
        "description": "Learning lab with full transparency",
    },
}

ROLE_ACCESS_POLICIES: dict[str, dict] = {
    "admin":         {"data_scope": "organization", "max_export_rows": 10_000_000, "can_view_financial": True},
    "manager":       {"data_scope": "organization", "max_export_rows": 2_000_000, "can_view_financial": True},
    "tech_engineer": {"data_scope": "organization", "max_export_rows": 5_000_000, "can_view_financial": True},
    "analyst":       {"data_scope": "department",   "max_export_rows": 1_000_000, "can_view_financial": True},
    "employee":      {"data_scope": "team",         "max_export_rows": 200_000,   "can_view_financial": False},
    "student":       {"data_scope": "sandbox",      "max_export_rows": 250_000,   "can_view_financial": True},
}


def can_view_financial(role: str) -> bool:
    return ROLE_ACCESS_POLICIES.get(role, {}).get("can_view_financial", False)


def allowed_pages(role: str) -> list[str]:
    return ROLE_PERMISSIONS.get(role, {}).get("pages", [])


def has_feature(role: str, feature: str) -> bool:
    return feature in ROLE_PERMISSIONS.get(role, {}).get("features", [])


def require_roles(*roles: str):
    """Dependency factory: restrict an endpoint to specific roles."""
    def _guard(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource.",
            )
        return user
    return _guard


def require_feature(feature: str):
    """Dependency factory: restrict an endpoint to a specific feature flag."""
    def _guard(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if not has_feature(user.role, feature):
            raise HTTPException(status_code=403, detail="Feature not permitted for your role.")
        return user
    return _guard