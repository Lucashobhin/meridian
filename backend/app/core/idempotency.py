"""Actor-scoped replay storage. Successful results and business writes share one commit."""
from datetime import datetime
from hashlib import sha256
import json
from typing import Callable, Annotated
from fastapi import Header
from pydantic import BaseModel
from sqlalchemy import DateTime, ForeignKey, JSON, String, UniqueConstraint, func, select
from sqlalchemy.orm import Mapped, mapped_column, Session
from app.core.database import Base
from app.core.domain import DomainError, lock_users, explain_actor
from app.modules.auth.models import Role
from app.modules.schools.models import School
from app.modules.schools.service import school_access


class IdempotencyKey(Base):
    __tablename__ = 'idempotency_keys'
    __table_args__ = (UniqueConstraint('actor_id', 'route', 'key', name='uq_idempotency_actor_route_key'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    route: Mapped[str] = mapped_column(String(160))
    key: Mapped[str] = mapped_column(String(128))
    request_hash: Mapped[str] = mapped_column(String(64))
    response: Mapped[dict] = mapped_column(JSON)
    school_id: Mapped[int] = mapped_column(ForeignKey('schools.id'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


KeyHeader = Annotated[str | None, Header(alias='Idempotency-Key', min_length=1, max_length=128, pattern=r'^[!-~]+$')]


def execute(db: Session, actor_id: int, roles: tuple[Role, ...], route: str, key: str | None,
            payload: dict, action: Callable[[], BaseModel], school_id_of: Callable[[BaseModel], int]):
    fingerprint = sha256(json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    try:
        # Serializes requests by the same actor, including role changes. The
        # unique constraint is a second line of defense. No committed reservations.
        lock_users(db, actor_id)
        explain_actor(db, actor_id, roles)
        if key is not None:
            existing = db.scalar(select(IdempotencyKey).where(IdempotencyKey.actor_id == actor_id, IdempotencyKey.route == route, IdempotencyKey.key == key))
            if existing:
                if db.scalar(select(School.id).where(School.id == existing.school_id, school_access(actor_id, roles))) is None:
                    raise DomainError('SCHOOL_NOT_FOUND', 404)
                if existing.request_hash != fingerprint:
                    raise DomainError('IDEMPOTENCY_KEY_REUSED', 409)
                result = existing.response
                db.rollback()
                return result
        result = action()
        response = result.model_dump(mode='json')
        if key is not None:
            db.add(IdempotencyKey(actor_id=actor_id, route=route, key=key, request_hash=fingerprint, response=response, school_id=school_id_of(result)))
        db.commit()
        return response
    except Exception:
        db.rollback()
        raise
