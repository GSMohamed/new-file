"""Auth endpoints: login, refresh, profile, 2FA setup."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import (
    create_access_token, create_refresh_token, decode_token,
    generate_totp_secret, totp_provisioning_uri,
)
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import CurrentUser, LoginRequest, RefreshRequest, TokenPair
from app.services import auth_service
from app.services.audit_service import log_action

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenPair)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    try:
        user = auth_service.authenticate(db, body.email, body.password, body.totp_code)
    except auth_service.LoginError as e:
        log_action(db, "anonymous", body.email, f"login_failed:{e.code}")
        status = 423 if e.code == "account_locked" else 401
        raise HTTPException(status_code=status, detail=e.message)
    log_action(db, str(user.id), user.email, "login_success")
    return TokenPair(
        access_token=create_access_token(user.id, user.role),
        refresh_token=create_refresh_token(user.id, user.role),
    )


@router.post("/refresh", response_model=TokenPair)
def refresh(body: RefreshRequest, db: Session = Depends(get_db)):
    payload = decode_token(body.refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token.")
    user = db.query(User).filter(User.id == int(payload["sub"])).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found.")
    return TokenPair(
        access_token=create_access_token(user.id, user.role),
        refresh_token=create_refresh_token(user.id, user.role),
    )


@router.get("/me", response_model=CurrentUser)
def me(user: CurrentUser = Depends(get_current_user)):
    return user


@router.post("/2fa/setup")
def setup_2fa(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    """Generate a TOTP secret; frontend renders the URI as a QR code."""
    db_user = db.query(User).filter(User.id == user.id).first()
    secret = generate_totp_secret()
    db_user.totp_secret = secret
    db.commit()
    return {"provisioning_uri": totp_provisioning_uri(secret, user.email)}


@router.post("/2fa/enable")
def enable_2fa(code: str, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.core.security import verify_totp
    db_user = db.query(User).filter(User.id == user.id).first()
    if not verify_totp(db_user.totp_secret, code):
        raise HTTPException(status_code=400, detail="Invalid code.")
    db_user.totp_enabled = True
    db.commit()
    return {"enabled": True}