"""
Unified error handling: user-friendly messages and optional logging.
Never expose internal details to the user.
"""
import logging
from typing import Optional

logger = logging.getLogger("dde")

# User-facing messages (keyed by context; can be extended for i18n)
MESSAGES = {
    "file_too_large": "الملف كبير جداً. الحد الأقصى {max_mb} ميجابايت. | File too large. Max {max_mb} MB.",
    "too_many_rows": "عدد الصفوف يتجاوز الحد ({max_rows:,}). قلل البيانات أو عيّن DDE_MAX_ROWS. | Too many rows (max {max_rows:,}).",
    "too_many_columns": "عدد الأعمدة يتجاوز الحد ({max_cols}). | Too many columns (max {max_cols}).",
    "refresh_failed": "فشل التحديث. تحقق من الاتصال أو المصدر. | Refresh failed. Check connection or source.",
    "upload_error": "خطأ في قراءة الملف. تأكد من صيغة الملف. | Error reading file. Check file format.",
    "sql_invalid": "استعلام غير مسموح (استخدم جملة واحدة فقط). | Invalid query (single statement only).",
    "url_invalid": "رابط غير صالح. | Invalid URL.",
    "generic": "حدث خطأ. جرب مرة أخرى أو تواصل مع الدعم. | Something went wrong. Try again or contact support.",
}


def user_message(key: str, **kwargs) -> str:
    """Get a user-facing message; supports both Arabic and English text separated by |."""
    msg = MESSAGES.get(key, MESSAGES["generic"])
    try:
        return msg.format(**kwargs)
    except KeyError:
        return msg


def handle_error(exc: Exception, context: str = "generic", log: bool = True) -> str:
    """
    Log the real exception internally and return a safe user message.
    """
    if log:
        logger.exception("DDE error in %s: %s", context, exc)
    return user_message(context, **getattr(exc, "user_params", {}))


def validate_sql_single_statement(query: str) -> bool:
    """Allow only a single SQL statement (no semicolon followed by more code)."""
    if not query or not query.strip():
        return False
    stripped = query.strip().rstrip(";").strip()
    # After removing trailing semicolon, there must be no other semicolons (simple check)
    return ";" not in stripped


def validate_url_basic(url: str) -> bool:
    """Basic URL format check for Drive/Web sources."""
    if not url or not url.strip():
        return False
    u = url.strip().lower()
    return u.startswith("http://") or u.startswith("https://") or "drive.google" in u or "docs.google" in u
