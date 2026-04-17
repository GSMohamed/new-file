"""
Two-Factor Authentication (2FA) Module
Implements TOTP-based 2FA for enhanced security
"""
import os
import pyotp
import qrcode
import base64
import io
from typing import Optional, Tuple
from datetime import datetime
from sqlalchemy import Column, String, Boolean, DateTime, Integer

# 2FA configuration
TOTP_ISSUER_NAME = os.environ.get("DDE_TOTP_ISSUER", "Data Decision Engine")

class TwoFactorAuth:
    """Handles TOTP-based two-factor authentication."""
    
    @staticmethod
    def generate_secret() -> str:
        """Generate a new TOTP secret for a user."""
        return pyotp.random_base32()
    
    @staticmethod
    def get_provisioning_uri(secret: str, email: str) -> str:
        """
        Generate provisioning URI for QR code.
        This URI can be used with authenticator apps like Google Authenticator.
        """
        totp = pyotp.TOTP(secret)
        return totp.provisioning_uri(
            name=email,
            issuer_name=TOTP_ISSUER_NAME
        )
    
    @staticmethod
    def generate_qr_code(provisioning_uri: str) -> str:
        """
        Generate QR code as base64 string.
        """
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(provisioning_uri)
        qr.make(fit=True)
        
        # Create image
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to base64
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        img_str = base64.b64encode(buffer.getvalue()).decode()
        
        return f"data:image/png;base64,{img_str}"
    
    @staticmethod
    def verify_token(secret: str, token: str) -> bool:
        """
        Verify a TOTP token.
        
        Args:
            secret: User's TOTP secret
            token: The token entered by user
            
        Returns:
            True if token is valid
        """
        if not secret or not token:
            return False
        
        try:
            totp = pyotp.TOTP(secret)
            # Allow 1 time step (30 seconds) tolerance
            return totp.verify(token, valid_window=1)
        except Exception:
            return False
    
    @staticmethod
    def generate_backup_codes(count: int = 10) -> list:
        """
        Generate backup codes for account recovery.
        
        Returns:
            List of backup codes (each 8 characters)
        """
        import secrets
        codes = []
        for _ in range(count):
            code = secrets.token_hex(4).upper()  # 8 characters
            codes.append(code)
        return codes


class TwoFactorAuthManager:
    """Manages 2FA state and operations."""
    
    def __init__(self, db_session):
        self.db = db_session
    
    def enable_2fa(self, user_id: int, email: str) -> dict:
        """
        Enable 2FA for a user.
        
        Returns:
            dict with secret, qr_code, backup_codes
        """
        # Generate secret
        secret = TwoFactorAuth.generate_secret()
        
        # Generate provisioning URI and QR code
        provisioning_uri = TwoFactorAuth.get_provisioning_uri(secret, email)
        qr_code = TwoFactorAuth.generate_qr_code(provisioning_uri)
        
        # Generate backup codes
        backup_codes = TwoFactorAuth.generate_backup_codes()
        
        # Store in database (in production, encrypt the secret)
        # This would update the user's 2fa_secret field
        
        return {
            "secret": secret,
            "qr_code": qr_code,
            "backup_codes": backup_codes,
            "provisioning_uri": provisioning_uri
        }
    
    def verify_and_enable(self, user_id: int, token: str, secret: str) -> bool:
        """
        Verify initial token and fully enable 2FA.
        
        Returns:
            True if token is valid and 2FA is enabled
        """
        if TwoFactorAuth.verify_token(secret, token):
            # In production: Update user record to mark 2FA as enabled
            return True
        return False
    
    def disable_2fa(self, user_id: int) -> bool:
        """Disable 2FA for a user."""
        # In production: Clear user's 2FA secret
        return True
    
    def verify_login(self, user_id: int, token: str) -> bool:
        """Verify 2FA token during login."""
        # In production: Get user's secret from database
        # and verify the token
        return TwoFactorAuth.verify_token("user_secret_here", token)
    
    def verify_backup_code(self, user_id: int, backup_code: str) -> bool:
        """Verify a backup code."""
        # In production: Check against stored hashed backup codes
        # and remove used code
        return False


# Login attempt tracking for brute force protection
class LoginAttemptTracker:
    """Tracks login attempts to prevent brute force attacks."""
    
    MAX_ATTEMPTS = int(os.environ.get("DDE_MAX_LOGIN_ATTEMPTS", "5"))
    LOCKOUT_DURATION_MINUTES = 30
    
    def __init__(self):
        self.attempts = {}  # email -> list of timestamps
    
    def record_attempt(self, email: str, success: bool):
        """Record a login attempt."""
        if email not in self.attempts:
            self.attempts[email] = []
        
        now = datetime.now()
        self.attempts[email].append({
            "timestamp": now,
            "success": success
        })
        
        # Clean old attempts (older than lockout duration)
        cutoff = now - __import__('datetime').timedelta(minutes=self.LOCKOUT_DURATION_MINUTES)
        self.attempts[email] = [
            a for a in self.attempts[email] 
            if a["timestamp"] > cutoff
        ]
    
    def is_locked_out(self, email: str) -> Tuple[bool, Optional[int]]:
        """
        Check if user is locked out due to failed attempts.
        
        Returns:
            Tuple of (is_locked, remaining_minutes)
        """
        if email not in self.attempts:
            return False, None
        
        recent_failed = [
            a for a in self.attempts[email] 
            if not a["success"] and 
            a["timestamp"] > datetime.now() - __import__('datetime').timedelta(minutes=self.LOCKOUT_DURATION_MINUTES)
        ]
        
        if len(recent_failed) >= self.MAX_ATTEMPTS:
            # Calculate remaining lockout time
            latest_attempt = max(a["timestamp"] for a in recent_failed)
            elapsed = (datetime.now() - latest_attempt).total_seconds() / 60
            remaining = max(0, self.LOCKOUT_DURATION_MINUTES - int(elapsed))
            return True, remaining
        
        return False, None
    
    def get_remaining_attempts(self, email: str) -> int:
        """Get number of remaining login attempts before lockout."""
        if email not in self.attempts:
            return self.MAX_ATTEMPTS
        
        recent_failed = [
            a for a in self.attempts[email] 
            if not a["success"] and 
            a["timestamp"] > datetime.now() - __import__('datetime').timedelta(minutes=self.LOCKOUT_DURATION_MINUTES)
        ]
        
        return max(0, self.MAX_ATTEMPTS - len(recent_failed))


# Global instances
login_tracker = LoginAttemptTracker()
