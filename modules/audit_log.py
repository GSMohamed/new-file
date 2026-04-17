"""
Simple audit log: who did what and when.
Writes to data/audit.jsonl (one JSON object per line). No PII in details.
"""
import os
import json
import io
import csv
from datetime import datetime
from typing import Any, Optional, List, Dict

AUDIT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
AUDIT_FILE = os.path.join(AUDIT_DIR, "audit.jsonl")


def _ensure_dir():
    os.makedirs(AUDIT_DIR, exist_ok=True)


def log_action(user_id: Any, user_email: str, action: str, details: Optional[dict] = None):
    """
    Append an audit entry. details should be safe (no passwords, no raw data).
    """
    try:
        _ensure_dir()
        entry = {
            "ts": datetime.utcnow().isoformat() + "Z",
            "user_id": str(user_id),
            "user_email": user_email[:50] if user_email else "",
            "action": action,
            "details": details or {},
        }
        with open(AUDIT_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception:
        pass  # Don't break app if audit fails


def read_audit_entries(limit: int = 5000,
                       action: Optional[str] = None,
                       user_email: Optional[str] = None) -> List[Dict[str, Any]]:
    """Read recent audit entries with optional filters."""
    _ensure_dir()
    if not os.path.exists(AUDIT_FILE):
        return []

    rows: List[Dict[str, Any]] = []
    try:
        with open(AUDIT_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                except Exception:
                    continue

                if action and entry.get("action") != action:
                    continue
                if user_email and str(entry.get("user_email", "")).lower() != user_email.lower():
                    continue
                rows.append(entry)
    except Exception:
        return []

    rows = rows[-max(1, int(limit)):]
    rows.reverse()  # newest first
    return rows


def export_audit_entries_csv(entries: List[Dict[str, Any]]) -> bytes:
    """Export audit entries to CSV bytes."""
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["ts", "user_id", "user_email", "action", "details_json"])
    writer.writeheader()
    for item in entries:
        writer.writerow(
            {
                "ts": item.get("ts", ""),
                "user_id": item.get("user_id", ""),
                "user_email": item.get("user_email", ""),
                "action": item.get("action", ""),
                "details_json": json.dumps(item.get("details", {}), ensure_ascii=False),
            }
        )
    return output.getvalue().encode("utf-8")
