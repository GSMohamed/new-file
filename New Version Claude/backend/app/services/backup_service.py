"""Backup & restore: snapshot the SQLite DB + knowledge base into a zip."""
import io
import os
import zipfile
from datetime import datetime

from app.core.config import settings

_KB = os.environ.get("DDE_KB_PATH", "data/knowledge_base.json")


def create_backup() -> tuple[bytes, str]:
    """Return (zip_bytes, filename). Includes DB file (sqlite) + knowledge base."""
    buf = io.BytesIO()
    stamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        if settings.DB_TYPE == "sqlite" and os.path.exists(settings.DB_PATH):
            z.write(settings.DB_PATH, arcname="platform.db")
        if os.path.exists(_KB):
            z.write(_KB, arcname="knowledge_base.json")
    buf.seek(0)
    return buf.getvalue(), f"dde_backup_{stamp}.zip"


def list_backups(backup_dir: str = "backups") -> list[dict]:
    if not os.path.isdir(backup_dir):
        return []
    out = []
    for f in sorted(os.listdir(backup_dir), reverse=True):
        p = os.path.join(backup_dir, f)
        out.append({"name": f, "size_kb": round(os.path.getsize(p) / 1024, 1),
                    "created": datetime.utcfromtimestamp(os.path.getmtime(p)).isoformat()})
    return out