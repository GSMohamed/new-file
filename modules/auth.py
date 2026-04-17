"""
Authentication & Authorization Module
Handles user authentication, role-based access control, and session management.
Uses SQLAlchemy for persistence (SQLite dev / PostgreSQL prod) and bcrypt for password hashing.
"""
import os
import hashlib
import json
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any
import streamlit as st

# SQLAlchemy imports
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

# Import database configuration
from modules.database import engine, SessionLocal

# Password hashing
try:
    import bcrypt
    BCRYPT_AVAILABLE = True
except ImportError:
    BCRYPT_AVAILABLE = False

Base = declarative_base()

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
ENTITLEMENTS_FILE = os.path.join(DATA_DIR, "entitlements.json")
LOGIN_SECURITY_FILE = os.path.join(DATA_DIR, "login_security.json")

# ============================================
# DATABASE MODELS
# ============================================

class User(Base):
    """User account model with role-based access."""
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    display_name = Column(String(100), nullable=False)
    role = Column(String(50), nullable=False)  # manager, analyst, employee, student
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
    
    # Relationships
    sessions = relationship("LearningSession", back_populates="user")
    comments = relationship("ChartComment", back_populates="author")


class LearningSession(Base):
    """Saved learning sessions for portfolio management."""
    __tablename__ = 'learning_sessions'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    session_name = Column(String(255), nullable=False)
    file_name = Column(String(255), nullable=True)
    state_json = Column(Text, nullable=True)  # Serialized session state
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User", back_populates="sessions")


class ChartComment(Base):
    """Comments for corporate collaboration."""
    __tablename__ = 'chart_comments'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    chart_key = Column(String(255), nullable=False)  # Identifier for the chart
    comment_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    author = relationship("User", back_populates="comments")


# ============================================
# DATABASE ENGINE & SESSION
# ============================================

def init_db():
    """Initialize database tables."""
    Base.metadata.create_all(engine)


def _ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def _load_entitlements() -> Dict[str, Any]:
    """Load per-user enterprise entitlement overrides."""
    _ensure_data_dir()
    if not os.path.exists(ENTITLEMENTS_FILE):
        return {"users": {}}
    try:
        with open(ENTITLEMENTS_FILE, "r", encoding="utf-8") as f:
            payload = json.load(f)
        if isinstance(payload, dict) and "users" in payload and isinstance(payload["users"], dict):
            return payload
        return {"users": {}}
    except Exception:
        return {"users": {}}


def _save_entitlements(payload: Dict[str, Any]):
    """Persist entitlement overrides."""
    _ensure_data_dir()
    with open(ENTITLEMENTS_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def _int_env(name: str, default: int, minimum: int = 1, maximum: int = 10_000) -> int:
    """Parse integer environment settings safely."""
    raw = os.environ.get(name, str(default))
    try:
        value = int(str(raw).strip())
    except Exception:
        value = default
    return max(minimum, min(maximum, value))


def _load_login_security() -> Dict[str, Any]:
    """Load login guard state from disk."""
    _ensure_data_dir()
    if not os.path.exists(LOGIN_SECURITY_FILE):
        return {"users": {}}
    try:
        with open(LOGIN_SECURITY_FILE, "r", encoding="utf-8") as f:
            payload = json.load(f)
        if isinstance(payload, dict) and isinstance(payload.get("users"), dict):
            return payload
        return {"users": {}}
    except Exception:
        return {"users": {}}


def _save_login_security(payload: Dict[str, Any]):
    """Persist login guard state."""
    _ensure_data_dir()
    with open(LOGIN_SECURITY_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def _parse_iso_datetime(value: Optional[str]) -> Optional[datetime]:
    if not value or not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", ""))
    except Exception:
        return None


def _lockout_policy() -> Dict[str, int]:
    return {
        "max_attempts": _int_env("DDE_LOGIN_MAX_ATTEMPTS", 5, minimum=2, maximum=20),
        "lock_minutes": _int_env("DDE_LOGIN_LOCK_MINUTES", 15, minimum=1, maximum=1_440),
    }


def get_login_guard_state(email: str) -> Dict[str, Any]:
    """Get lockout state for an account."""
    policy = _lockout_policy()
    email_norm = (email or "").strip().lower()
    default_state = {
        "email": email_norm,
        "blocked": False,
        "remaining_seconds": 0,
        "failed_attempts": 0,
        "max_attempts": policy["max_attempts"],
        "lock_minutes": policy["lock_minutes"],
        "locked_until": None,
    }
    if not email_norm:
        return default_state

    payload = _load_login_security()
    users = payload.setdefault("users", {})
    record = users.get(email_norm, {}) if isinstance(users.get(email_norm), dict) else {}
    now = datetime.utcnow()

    failed_attempts = int(record.get("failed_attempts", 0)) if str(record.get("failed_attempts", 0)).isdigit() else 0
    locked_until_dt = _parse_iso_datetime(record.get("locked_until"))
    blocked = bool(locked_until_dt and locked_until_dt > now)
    remaining_seconds = int((locked_until_dt - now).total_seconds()) if blocked else 0

    # Auto-clear expired locks.
    if locked_until_dt and not blocked:
        record["locked_until"] = None
        users[email_norm] = record
        _save_login_security(payload)

    return {
        "email": email_norm,
        "blocked": blocked,
        "remaining_seconds": max(0, remaining_seconds),
        "failed_attempts": max(0, failed_attempts),
        "max_attempts": policy["max_attempts"],
        "lock_minutes": policy["lock_minutes"],
        "locked_until": locked_until_dt.isoformat() + "Z" if blocked and locked_until_dt else None,
    }


def record_login_failure(email: str) -> Dict[str, Any]:
    """Record failed login and lock user temporarily if threshold exceeded."""
    email_norm = (email or "").strip().lower()
    if not email_norm:
        return get_login_guard_state(email_norm)

    payload = _load_login_security()
    users = payload.setdefault("users", {})
    record = users.get(email_norm, {}) if isinstance(users.get(email_norm), dict) else {}
    policy = _lockout_policy()
    now = datetime.utcnow()

    failed_attempts = int(record.get("failed_attempts", 0)) if str(record.get("failed_attempts", 0)).isdigit() else 0
    failed_attempts += 1
    record["failed_attempts"] = failed_attempts
    record["last_failed_at"] = now.isoformat() + "Z"

    if failed_attempts >= policy["max_attempts"]:
        record["locked_until"] = (now + timedelta(minutes=policy["lock_minutes"])).isoformat() + "Z"

    users[email_norm] = record
    _save_login_security(payload)
    return get_login_guard_state(email_norm)


def record_login_success(email: str) -> bool:
    """Clear failed attempts after successful login."""
    email_norm = (email or "").strip().lower()
    if not email_norm:
        return False
    payload = _load_login_security()
    users = payload.setdefault("users", {})
    record = users.get(email_norm, {}) if isinstance(users.get(email_norm), dict) else {}
    record["failed_attempts"] = 0
    record["locked_until"] = None
    record["last_success_at"] = datetime.utcnow().isoformat() + "Z"
    users[email_norm] = record
    _save_login_security(payload)
    return True


def clear_login_lock(email: str) -> bool:
    """Manually clear account lock and failed attempts."""
    email_norm = (email or "").strip().lower()
    if not email_norm:
        return False
    payload = _load_login_security()
    users = payload.setdefault("users", {})
    record = users.get(email_norm, {}) if isinstance(users.get(email_norm), dict) else {}
    record["failed_attempts"] = 0
    record["locked_until"] = None
    record["unlocked_at"] = datetime.utcnow().isoformat() + "Z"
    users[email_norm] = record
    _save_login_security(payload)
    return True


def get_login_security_summary(limit: int = 500) -> Dict[str, Any]:
    """Aggregate lockout and failed-attempt information."""
    payload = _load_login_security()
    users = payload.get("users", {})
    if not isinstance(users, dict):
        users = {}

    rows: List[Dict[str, Any]] = []
    total_failed = 0
    blocked_count = 0
    for email, record in users.items():
        if not isinstance(record, dict):
            continue
        state = get_login_guard_state(email)
        failed_attempts = int(state.get("failed_attempts", 0))
        total_failed += failed_attempts
        if state.get("blocked"):
            blocked_count += 1
        if failed_attempts > 0 or state.get("blocked"):
            rows.append(
                {
                    "email": email,
                    "failed_attempts": failed_attempts,
                    "blocked": bool(state.get("blocked")),
                    "remaining_seconds": int(state.get("remaining_seconds", 0)),
                    "locked_until": state.get("locked_until"),
                    "last_failed_at": record.get("last_failed_at"),
                    "last_success_at": record.get("last_success_at"),
                }
            )

    rows = sorted(rows, key=lambda r: (not r["blocked"], -r["failed_attempts"], r["email"]))[:max(1, int(limit))]
    policy = _lockout_policy()
    return {
        "max_attempts": policy["max_attempts"],
        "lock_minutes": policy["lock_minutes"],
        "tracked_accounts": len(rows),
        "blocked_accounts": blocked_count,
        "total_failed_attempts": total_failed,
        "accounts": rows,
    }


# ============================================
# PASSWORD UTILITIES
# ============================================

def hash_password(password: str) -> str:
    """Hash a password using bcrypt or fallback to SHA256."""
    if BCRYPT_AVAILABLE:
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    else:
        # Fallback to SHA256 if bcrypt is not available
        return hashlib.sha256(password.encode('utf-8')).hexdigest()


def verify_password(password: str, hashed: str) -> bool:
    """Verify a password against a hash."""
    if BCRYPT_AVAILABLE:
        try:
            return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
        except:
            # Fallback comparison for SHA256 hashes
            return hashlib.sha256(password.encode('utf-8')).hexdigest() == hashed
    else:
        return hashlib.sha256(password.encode('utf-8')).hexdigest() == hashed


# ============================================
# AUTHENTICATION FUNCTIONS
# ============================================

def authenticate(email: str, password: str) -> Optional[Dict]:
    """
    Authenticate a user by email and password.
    Returns user dict if successful, None otherwise.
    """
    # Trim whitespace from inputs (user-friendly)
    email = email.strip().lower() if email else ""
    password = password.strip() if password else ""

    if email:
        lock_state = get_login_guard_state(email)
        if lock_state.get("blocked"):
            return None

    session = SessionLocal()
    try:
        user = session.query(User).filter(User.email == email, User.is_active == True).first()
        if user and verify_password(password, user.password_hash):
            # Update last login
            user.last_login = datetime.utcnow()
            session.commit()
            record_login_success(email)
            return {
                "id": user.id,
                "email": user.email,
                "display_name": user.display_name,
                "role": user.role
            }
        if email and password:
            record_login_failure(email)
        return None
    finally:
        session.close()


def is_sso_enforced() -> bool:
    """Whether enterprise policy requires SSO login."""
    return os.environ.get("DDE_SSO_ENFORCED", "false").lower() == "true"


def get_user_by_id(user_id: int) -> Optional[Dict]:
    """Retrieve user by ID."""
    session = SessionLocal()
    try:
        user = session.query(User).filter(User.id == user_id).first()
        if user:
            return {
                "id": user.id,
                "email": user.email,
                "display_name": user.display_name,
                "role": user.role
            }
        return None
    finally:
        session.close()


def _upsert_user(email: str, display_name: str, role: str,
                 is_active: bool = True, password: Optional[str] = None) -> Dict[str, Any]:
    """Create or update a user record."""
    session = SessionLocal()
    try:
        user = session.query(User).filter(User.email == email).first()
        if user:
            user.display_name = display_name or user.display_name
            user.role = role or user.role
            user.is_active = is_active
            if password:
                user.password_hash = hash_password(password)
            session.commit()
        else:
            generated_password = password or secrets.token_urlsafe(24)
            user = User(
                email=email,
                password_hash=hash_password(generated_password),
                display_name=display_name or email.split("@")[0],
                role=role,
                is_active=is_active,
            )
            session.add(user)
            session.commit()
        return {
            "id": user.id,
            "email": user.email,
            "display_name": user.display_name,
            "role": user.role,
            "is_active": user.is_active,
        }
    finally:
        session.close()


def _resolve_role_from_claims(claims: Dict[str, Any]) -> str:
    """Map SSO/SCIM claims to an internal role."""
    allowed_roles = set(ROLE_PERMISSIONS.keys())
    default_role = os.environ.get("DDE_SSO_DEFAULT_ROLE", "analyst").lower()
    if default_role not in allowed_roles:
        default_role = "analyst"

    explicit_role = claims.get("role")
    if isinstance(explicit_role, str):
        role_norm = explicit_role.lower().strip()
        if role_norm in allowed_roles:
            return role_norm

    explicit_roles = claims.get("roles")
    if isinstance(explicit_roles, list):
        for role_item in explicit_roles:
            if isinstance(role_item, str):
                role_norm = role_item.lower().strip()
                if role_norm in allowed_roles:
                    return role_norm

    group_map_default = {
        "executives": "manager",
        "managers": "manager",
        "analysts": "analyst",
        "engineers": "tech_engineer",
        "employees": "employee",
        "students": "student",
    }
    group_map_env = os.environ.get("DDE_SSO_GROUP_ROLE_MAP", "").strip()
    if group_map_env:
        try:
            parsed = json.loads(group_map_env)
            if isinstance(parsed, dict):
                group_map_default.update({str(k).lower(): str(v).lower() for k, v in parsed.items()})
        except Exception:
            pass

    groups = claims.get("groups", [])
    if isinstance(groups, str):
        groups = [groups]
    if isinstance(groups, list):
        for group in groups:
            group_key = str(group).lower().strip()
            mapped_role = group_map_default.get(group_key)
            if mapped_role in allowed_roles:
                return mapped_role

    return default_role


def authenticate_sso_token(id_token: str) -> Optional[Dict[str, Any]]:
    """
    Authenticate user via enterprise SSO token.
    Expected token format: JWT (HS256 by default).
    """
    token = (id_token or "").strip()
    if not token:
        return None

    try:
        from jose import jwt
    except Exception:
        return None

    algorithms = [a.strip() for a in os.environ.get("DDE_SSO_ALGORITHMS", "HS256").split(",") if a.strip()]
    secret = os.environ.get("DDE_SSO_JWT_SECRET", "")
    audience = os.environ.get("DDE_SSO_AUDIENCE", "").strip()
    issuer = os.environ.get("DDE_SSO_ISSUER", "").strip()
    insecure_mode = os.environ.get("DDE_SSO_ALLOW_INSECURE", "false").lower() == "true"

    try:
        decode_options = {
            "verify_signature": not insecure_mode,
            "verify_aud": bool(audience),
            "verify_iss": bool(issuer),
        }
        claims = jwt.decode(
            token,
            secret if not insecure_mode else None,
            algorithms=algorithms,
            audience=audience or None,
            issuer=issuer or None,
            options=decode_options,
        )
    except Exception:
        return None

    email = (
        claims.get("email")
        or claims.get("upn")
        or claims.get("preferred_username")
        or claims.get("sub")
    )
    if not email:
        return None

    role = _resolve_role_from_claims(claims)
    display_name = claims.get("name") or claims.get("display_name") or str(email).split("@")[0]
    user = _upsert_user(
        email=str(email).strip().lower(),
        display_name=display_name,
        role=role,
        is_active=True,
        password=secrets.token_urlsafe(20),
    )
    user["auth_source"] = "sso"
    user["sso_provider"] = claims.get("iss", "enterprise-idp")
    user["sso_subject"] = claims.get("sub")
    return user


def provision_scim_users(payload: Any) -> Dict[str, Any]:
    """
    SCIM-style bulk provisioning.
    Supports:
    - {"Resources": [...]}
    - {"users": [...]}
    - [...]
    """
    resources = []
    if isinstance(payload, dict):
        if isinstance(payload.get("Resources"), list):
            resources = payload["Resources"]
        elif isinstance(payload.get("users"), list):
            resources = payload["users"]
        else:
            resources = [payload]
    elif isinstance(payload, list):
        resources = payload

    summary = {
        "processed": 0,
        "created_or_updated": 0,
        "deactivated": 0,
        "errors": 0,
        "messages": [],
    }

    for item in resources:
        summary["processed"] += 1
        try:
            if not isinstance(item, dict):
                raise ValueError("Invalid user record format.")

            email = (
                item.get("userName")
                or item.get("email")
                or (item.get("emails", [{}])[0].get("value") if isinstance(item.get("emails"), list) and item.get("emails") else None)
            )
            if not email:
                raise ValueError("Missing email/userName.")

            name_obj = item.get("name", {}) if isinstance(item.get("name"), dict) else {}
            display_name = (
                item.get("displayName")
                or name_obj.get("formatted")
                or " ".join([name_obj.get("givenName", ""), name_obj.get("familyName", "")]).strip()
                or str(email).split("@")[0]
            )

            active = bool(item.get("active", True))
            claims_for_role = {
                "role": item.get("role"),
                "roles": [r.get("value") for r in item.get("roles", []) if isinstance(r, dict)] if isinstance(item.get("roles"), list) else [],
                "groups": item.get("groups", []),
            }
            role = _resolve_role_from_claims(claims_for_role)

            _upsert_user(
                email=str(email).strip().lower(),
                display_name=display_name,
                role=role,
                is_active=active,
                password=secrets.token_urlsafe(16),
            )

            if active:
                summary["created_or_updated"] += 1
            else:
                summary["deactivated"] += 1
        except Exception as e:
            summary["errors"] += 1
            summary["messages"].append(str(e))

    return summary


# ============================================
# ROLE-BASED ACCESS CONTROL
# ============================================

ROLE_PERMISSIONS = {
    "manager": {
        "pages": ["insights_hub", "forecasting", "research_lab", "settings"],
        "features": ["pdf_export", "trust_audit", "view_comments"],
        "description": "Executive dashboard access with strategic insights"
    },
    "tech_engineer": {
        "pages": ["data_lab", "command_center", "forecasting", "research_lab", "settings"],
        "features": ["admin_access", "training_lab", "rule_management"],
        "description": "System Architect & AI Trainer"
    },
    "analyst": {
        "pages": ["data_lab", "logic_engine", "insights_hub", "forecasting", "research_lab", "settings"],
        "features": ["edit_mode", "correlation_maps", "add_comments", "view_comments"],
        "description": "Full analytical suite with data manipulation"
    },
    "employee": {
        "pages": ["insights_hub", "research_lab", "settings"],
        "features": ["view_comments"],
        "description": "Operational dashboard with masked financial data"
    },
    "student": {
        "pages": ["data_lab", "logic_engine", "forecasting", "research_lab", "settings"],
        "features": ["edit_mode", "simulation", "why_log", "portfolio", "sandbox"],
        "description": "Learning lab with full transparency and experimentation"
    }
}


ROLE_ACCESS_POLICIES = {
    "manager": {"data_scope": "organization", "max_export_rows": 2_000_000, "can_view_financial": True},
    "tech_engineer": {"data_scope": "organization", "max_export_rows": 5_000_000, "can_view_financial": True},
    "analyst": {"data_scope": "department", "max_export_rows": 1_000_000, "can_view_financial": True},
    "employee": {"data_scope": "team", "max_export_rows": 200_000, "can_view_financial": False},
    "student": {"data_scope": "sandbox", "max_export_rows": 250_000, "can_view_financial": True},
}


def get_user_entitlements(user_email: str) -> Dict[str, Any]:
    """Get enterprise entitlement overrides for a user."""
    if not user_email:
        return {}
    payload = _load_entitlements()
    return payload.get("users", {}).get(user_email.lower(), {})


def set_user_entitlements(user_email: str, entitlements: Dict[str, Any]) -> bool:
    """Set enterprise entitlement overrides for a user."""
    if not user_email:
        return False
    payload = _load_entitlements()
    users = payload.setdefault("users", {})
    users[user_email.lower()] = entitlements or {}
    _save_entitlements(payload)
    return True


def clear_user_entitlements(user_email: str) -> bool:
    """Clear user entitlement overrides."""
    if not user_email:
        return False
    payload = _load_entitlements()
    users = payload.setdefault("users", {})
    if user_email.lower() in users:
        users.pop(user_email.lower(), None)
        _save_entitlements(payload)
    return True


def get_allowed_pages(role: str, user_email: Optional[str] = None) -> List[str]:
    """Get effective allowed pages for a role/user."""
    pages = set(ROLE_PERMISSIONS.get(role, {}).get("pages", []))
    if user_email:
        ent = get_user_entitlements(user_email)
        for page in ent.get("grant_pages", []):
            pages.add(page)
        for page in ent.get("deny_pages", []):
            pages.discard(page)
    return sorted(pages)


def has_feature(role: str, feature: str, user_email: Optional[str] = None) -> bool:
    """Check effective feature access for a role/user."""
    features = set(ROLE_PERMISSIONS.get(role, {}).get("features", []))
    if user_email:
        ent = get_user_entitlements(user_email)
        for f in ent.get("grant_features", []):
            features.add(f)
        for f in ent.get("deny_features", []):
            features.discard(f)
    return feature in features


def get_effective_access_policy(role: str, user_email: Optional[str] = None) -> Dict[str, Any]:
    """Get resolved access policy for role + entitlement overrides."""
    policy = dict(ROLE_ACCESS_POLICIES.get(role, {}))
    policy["pages"] = get_allowed_pages(role, user_email=user_email)
    base_features = set(ROLE_PERMISSIONS.get(role, {}).get("features", []))

    if user_email:
        ent = get_user_entitlements(user_email)
        base_features.update(ent.get("grant_features", []))
        base_features.difference_update(set(ent.get("deny_features", [])))
        if isinstance(ent.get("data_scope"), str):
            policy["data_scope"] = ent["data_scope"]
        if isinstance(ent.get("max_export_rows"), int):
            policy["max_export_rows"] = ent["max_export_rows"]
        if isinstance(ent.get("can_view_financial"), bool):
            policy["can_view_financial"] = ent["can_view_financial"]

    policy["features"] = sorted(base_features)
    return policy


def get_permission_catalog() -> Dict[str, List[str]]:
    """Return union catalog of pages/features used in policies."""
    pages = set()
    features = set()
    for entry in ROLE_PERMISSIONS.values():
        pages.update(entry.get("pages", []))
        features.update(entry.get("features", []))
    return {
        "pages": sorted(pages),
        "features": sorted(features),
    }


def get_role_description(role: str) -> str:
    """Get human-readable description of a role."""
    return ROLE_PERMISSIONS.get(role, {}).get("description", "Unknown role")


# ============================================
# SEED DATA (PRE-POPULATED ACCOUNTS)
# ============================================

SEED_USERS = [
    # Managers (3)
    {"email": "manager1@platform.com", "password": "manager123", "display_name": "Ahmed Hassan (Director)", "role": "manager"},
    {"email": "manager2@platform.com", "password": "manager123", "display_name": "Sara Mohamed (VP Sales)", "role": "manager"},
    {"email": "manager3@platform.com", "password": "manager123", "display_name": "Omar Khalil (CEO)", "role": "manager"},
    
    # Analysts (5)
    {"email": "analyst1@platform.com", "password": "analyst123", "display_name": "Nour Ibrahim (Senior Analyst)", "role": "analyst"},
    {"email": "analyst2@platform.com", "password": "analyst123", "display_name": "Youssef Ali (Data Scientist)", "role": "analyst"},
    {"email": "analyst3@platform.com", "password": "analyst123", "display_name": "Mona Samir (BI Analyst)", "role": "analyst"},
    {"email": "analyst4@platform.com", "password": "analyst123", "display_name": "Karim Nasser (Statistician)", "role": "analyst"},
    {"email": "analyst5@platform.com", "password": "analyst123", "display_name": "Layla Farouk (ML Engineer)", "role": "analyst"},
    
    # Employees (5)
    {"email": "employee1@platform.com", "password": "employee123", "display_name": "Mahmoud Adel (Sales Rep)", "role": "employee"},
    {"email": "employee2@platform.com", "password": "employee123", "display_name": "Fatma Gamal (Accountant)", "role": "employee"},
    {"email": "employee3@platform.com", "password": "employee123", "display_name": "Hassan Yousry (Logistics)", "role": "employee"},
    {"email": "employee4@platform.com", "password": "employee123", "display_name": "Rania Hosny (HR)", "role": "employee"},
    {"email": "employee5@platform.com", "password": "employee123", "display_name": "Tarek Magdy (Support)", "role": "employee"},
    
    # Tech Engineers (1)
    {"email": "engineer1@platform.com", "password": "engineer123", "display_name": "Eng. System Master", "role": "tech_engineer"},
    
    # Students (10)
    {"email": "student1@platform.com", "password": "learn123", "display_name": "Student 01 (Learner)", "role": "student"},
    {"email": "student2@platform.com", "password": "learn123", "display_name": "Student 02 (Learner)", "role": "student"},
    {"email": "student3@platform.com", "password": "learn123", "display_name": "Student 03 (Learner)", "role": "student"},
    {"email": "student4@platform.com", "password": "learn123", "display_name": "Student 04 (Learner)", "role": "student"},
    {"email": "student5@platform.com", "password": "learn123", "display_name": "Student 05 (Learner)", "role": "student"},
    {"email": "student6@platform.com", "password": "learn123", "display_name": "Student 06 (Learner)", "role": "student"},
    {"email": "student7@platform.com", "password": "learn123", "display_name": "Student 07 (Learner)", "role": "student"},
    {"email": "student8@platform.com", "password": "learn123", "display_name": "Student 08 (Learner)", "role": "student"},
    {"email": "student9@platform.com", "password": "learn123", "display_name": "Student 09 (Learner)", "role": "student"},
    {"email": "student10@platform.com", "password": "learn123", "display_name": "Student 10 (Learner)", "role": "student"},
]


def seed_database():
    """Populate database with initial users if missing."""
    session = SessionLocal()
    try:
        added_count = 0
        for user_data in SEED_USERS:
            # Check if user already exists
            exists = session.query(User).filter(User.email == user_data["email"]).first()
            if not exists:
                user = User(
                    email=user_data["email"],
                    password_hash=hash_password(user_data["password"]),
                    display_name=user_data["display_name"],
                    role=user_data["role"]
                )
                session.add(user)
                added_count += 1
        
        if added_count > 0:
            session.commit()
            print(f"Database updated: Added {added_count} missing users.")
    except Exception as e:
        session.rollback()
        print(f"Seed failed: {e}")
    finally:
        session.close()


def list_users(limit: int = 1000) -> List[Dict[str, Any]]:
    """List platform users for admin/SCIM operations."""
    session = SessionLocal()
    try:
        rows = (
            session.query(User)
            .order_by(User.created_at.desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "id": u.id,
                "email": u.email,
                "display_name": u.display_name,
                "role": u.role,
                "is_active": bool(u.is_active),
                "created_at": u.created_at.isoformat() if u.created_at else None,
                "last_login": u.last_login.isoformat() if u.last_login else None,
            }
            for u in rows
        ]
    finally:
        session.close()


# ============================================
# STREAMLIT SESSION HELPERS
# ============================================

def init_auth_state():
    """Initialize authentication state in Streamlit session."""
    if 'authenticated' not in st.session_state:
        st.session_state['authenticated'] = False
    if 'current_user' not in st.session_state:
        st.session_state['current_user'] = None
    if 'user_role' not in st.session_state:
        st.session_state['user_role'] = None


def login_user(user_dict: Dict):
    """Set user as logged in."""
    email = user_dict.get("email", "")
    role = user_dict.get("role")
    user_dict = dict(user_dict)
    user_dict["entitlements"] = get_user_entitlements(email)
    user_dict["effective_policy"] = get_effective_access_policy(role, user_email=email)

    st.session_state['authenticated'] = True
    st.session_state['current_user'] = user_dict
    st.session_state['user_role'] = user_dict['role']


def logout_user():
    """Log out current user."""
    st.session_state['authenticated'] = False
    st.session_state['current_user'] = None
    st.session_state['user_role'] = None


def is_authenticated() -> bool:
    """Check if user is authenticated."""
    return st.session_state.get('authenticated', False)


def get_current_role() -> Optional[str]:
    """Get current user's role."""
    return st.session_state.get('user_role')


# ============================================
# INITIALIZE ON IMPORT
# ============================================

init_db()
seed_database()
