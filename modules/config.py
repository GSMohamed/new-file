"""
Platform configuration from environment variables.
Used for limits, paths, and feature flags to keep app.py clean and secure.
"""
import os

def _int(key: str, default: int) -> int:
    try:
        return int(os.environ.get(key, default))
    except ValueError:
        return default

# --- Data limits (speed & stability) ---
MAX_FILE_MB = _int("DDE_MAX_FILE_MB", 500)
MAX_ROWS = _int("DDE_MAX_ROWS", 2_000_000)
MAX_COLUMNS = _int("DDE_MAX_COLUMNS", 500)

# Bytes equivalent for upload check
MAX_FILE_BYTES = MAX_FILE_MB * 1024 * 1024

# --- Paths ---
DB_PATH = os.environ.get("DDE_DB_PATH", "")
