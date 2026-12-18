"""Append-only audit trail (replaces data/audit.jsonl)."""
import json

from sqlalchemy.orm import Session

from app.models.audit import AuditLog


def log_action(db: Session, actor_id: str, actor_email: str, action: str, details: dict | None = None) -> None:
    """Record an important event. Never store secrets/PII in details."""
    entry = AuditLog(
        actor_id=str(actor_id or "anonymous"),
        actor_email=(actor_email or "")[:255],
        action=action[:100],
        details=json.dumps(details, ensure_ascii=False) if details else None,
    )
    db.add(entry)
    db.commit()


def read_entries(db: Session, limit: int = 100) -> list[dict]:
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "actor_email": r.actor_email,
            "action": r.action,
            "details": json.loads(r.details) if r.details else None,
            "time": r.created_at.isoformat(),
        }
        for r in rows
    ]