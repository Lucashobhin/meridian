from sqlalchemy.orm import Session

from app.modules.audit.models import AuditLog


def record_audit(db: Session, *, actor_id: int | None, action: str,
                 entity_type: str, entity_id: int, school_id: int | None = None,
                 details: dict | None = None) -> None:
    """Append to the caller's transaction. Never commit independently."""
    db.add(AuditLog(actor_id=actor_id, action=action, entity_type=entity_type,
                    entity_id=entity_id, school_id=school_id, details=details or {}))
