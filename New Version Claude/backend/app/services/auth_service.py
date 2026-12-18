"""Authentication service: password auth, DB-backed login lockout, 2FA gate."""
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password, verify_password, verify_totp
from app.models.user import User


class LoginError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


def get_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email.strip().lower()).first()


def create_user(db: Session, email: str, display_name: str, password: str, role: str = "analyst") -> User:
    user = User(
        email=email.strip().lower(),
        display_name=display_name,
        password_hash=hash_password(password),
        role=role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _is_locked(user: User) -> bool:
    return bool(user.locked_until and user.locked_until > datetime.utcnow())


def authenticate(db: Session, email: str, password: str, totp_code: str | None) -> User:
    """Full login flow with lockout + optional 2FA. Raises LoginError on failure."""
    user = get_by_email(db, email)
    if not user or not user.is_active:
        raise LoginError("invalid_credentials", "Invalid email or password.")

    if _is_locked(user):
        remaining = int((user.locked_until - datetime.utcnow()).total_seconds() // 60) + 1
        raise LoginError("account_locked", f"Account locked. Try again in {remaining} min.")

    if not verify_password(password, user.password_hash):
        user.failed_attempts += 1
        if user.failed_attempts >= settings.LOGIN_MAX_ATTEMPTS:
            user.locked_until = datetime.utcnow() + timedelta(minutes=settings.LOGIN_LOCK_MINUTES)
            user.failed_attempts = 0
        db.commit()
        raise LoginError("invalid_credentials", "Invalid email or password.")

    # 2FA gate
    if user.totp_enabled:
        if not totp_code:
            raise LoginError("totp_required", "Two-factor code required.")
        if not verify_totp(user.totp_secret, totp_code):
            raise LoginError("totp_invalid", "Invalid two-factor code.")

    # success
    user.failed_attempts = 0
    user.locked_until = None
    user.last_login = datetime.utcnow()
    db.commit()
    return user