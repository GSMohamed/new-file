"""
Security Module
Handles data encryption, password policies, and security utilities
"""
import os
import secrets
import hashlib
import hmac
from typing import Optional
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64

# Security configuration from environment
ENCRYPTION_KEY = os.environ.get("DDE_ENCRYPTION_KEY", "")
SESSION_TIMEOUT = int(os.environ.get("DDE_SESSION_TIMEOUT", "60"))
MAX_LOGIN_ATTEMPTS = int(os.environ.get("DDE_MAX_LOGIN_ATTEMPTS", "5"))
MIN_PASSWORD_LENGTH = int(os.environ.get("DDE_MIN_PASSWORD_LENGTH", "8"))

class DataEncryption:
    """Handles encryption/decryption of sensitive data."""
    
    def __init__(self, key: Optional[str] = None):
        """Initialize with encryption key."""
        self.key = key or ENCRYPTION_KEY
        if not self.key:
            # Generate a temporary key for development (not for production!)
            self.key = Fernet.generate_key().decode()
        
        # Ensure key is valid for Fernet
        if len(self.key) != 44:
            # Derive proper key from provided key
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=b'dde_platform_salt',  # In production, use unique salt per instance
                iterations=100000,
            )
            key_bytes = base64.urlsafe_b64encode(kdf.derive(self.key.encode()))
            self.cipher = Fernet(key_bytes)
        else:
            self.cipher = Fernet(self.key.encode())
    
    def encrypt(self, data: str) -> str:
        """Encrypt string data."""
        if not data:
            return ""
        return self.cipher.encrypt(data.encode()).decode()
    
    def decrypt(self, encrypted_data: str) -> str:
        """Decrypt encrypted string."""
        if not encrypted_data:
            return ""
        try:
            return self.cipher.decrypt(encrypted_data.encode()).decode()
        except Exception:
            return ""
    
    def encrypt_dict(self, data: dict) -> dict:
        """Encrypt all string values in a dictionary."""
        encrypted = {}
        for key, value in data.items():
            if isinstance(value, str):
                encrypted[key] = self.encrypt(value)
            else:
                encrypted[key] = value
        return encrypted
    
    def decrypt_dict(self, data: dict) -> dict:
        """Decrypt all encrypted string values in a dictionary."""
        decrypted = {}
        for key, value in data.items():
            if isinstance(value, str):
                decrypted[key] = self.decrypt(value)
            else:
                decrypted[key] = value
        return decrypted


class PasswordPolicy:
    """Enforces password policies and validation."""
    
    @staticmethod
    def validate_password(password: str) -> tuple[bool, str]:
        """
        Validate password against policy.
        Returns (is_valid, error_message)
        """
        if len(password) < MIN_PASSWORD_LENGTH:
            return False, f"Password must be at least {MIN_PASSWORD_LENGTH} characters long"
        
        if not any(c.isupper() for c in password):
            return False, "Password must contain at least one uppercase letter"
        
        if not any(c.islower() for c in password):
            return False, "Password must contain at least one lowercase letter"
        
        if not any(c.isdigit() for c in password):
            return False, "Password must contain at least one digit"
        
        if not any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password):
            return False, "Password must contain at least one special character"
        
        return True, "Password meets all requirements"
    
    @staticmethod
    def generate_secure_password(length: int = 12) -> str:
        """Generate a secure random password."""
        alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$%^&*"
        while True:
            password = ''.join(secrets.choice(alphabet) for _ in range(length))
            is_valid, _ = PasswordPolicy.validate_password(password)
            if is_valid:
                return password


class SecurityAudit:
    """Handles security audit logging."""
    
    def __init__(self):
        self.encryption = DataEncryption()
    
    def hash_sensitive_data(self, data: str) -> str:
        """Create one-way hash of sensitive data for logging."""
        return hashlib.sha256(data.encode()).hexdigest()[:16]
    
    def verify_data_integrity(self, data: str, signature: str) -> bool:
        """Verify data integrity using HMAC."""
        if not ENCRYPTION_KEY:
            return True  # Skip verification if no key configured
        
        expected = hmac.new(
            ENCRYPTION_KEY.encode(),
            data.encode(),
            hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(expected, signature)


# Global instances
encryption = DataEncryption()
password_policy = PasswordPolicy()
security_audit = SecurityAudit()

def generate_encryption_key():
    """Generate a new encryption key for setup."""
    return Fernet.generate_key().decode()
