"""Unified error handling & input validation (port of errors.py)."""
import logging

logger = logging.getLogger("dde")

MESSAGES = {
    "file_too_large": "File too large. Max {max_mb} MB. | الملف كبير جداً. الحد {max_mb} م.ب.",
    "too_many_rows": "Too many rows (max {max_rows:,}). | عدد الصفوف يتجاوز الحد ({max_rows:,}).",
    "upload_error": "Error reading file. Check file format. | خطأ في قراءة الملف.",
    "sql_invalid": "Invalid query (single statement only). | استعلام غير مسموح.",
    "url_invalid": "Invalid URL. | رابط غير صالح.",
    "generic": "Something went wrong. Try again or contact support. | حدث خطأ.",
}


def user_message(key: str, **kwargs) -> str:
    msg = MESSAGES.get(key, MESSAGES["generic"])
    try:
        return msg.format(**kwargs)
    except KeyError:
        return msg


def handle_error(exc: Exception, context: str = "generic", log: bool = True) -> str:
    if log:
        logger.exception("DDE error in %s: %s", context, exc)
    return user_message(context, **getattr(exc, "user_params", {}))


def validate_sql_single_statement(query: str) -> bool:
    """Allow only a single statement; block chained SQL (basic injection guard)."""
    if not query or not query.strip():
        return False
    stripped = query.strip().rstrip(";").strip()
    if ";" in stripped:
        return False
    # only SELECT allowed for safety
    return stripped.lower().startswith(("select", "with"))


def validate_url_basic(url: str) -> bool:
    if not url or not url.strip():
        return False
    u = url.strip().lower()
    return u.startswith(("http://", "https://")) or "drive.google" in u or "docs.google" in u