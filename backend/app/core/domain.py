from sqlalchemy import select
from sqlalchemy.orm import Session, aliased

from app.modules.auth.models import Role, User


class DomainError(Exception):
    def __init__(self, code: str, status: int):
        super().__init__(code)
        self.code = code
        self.status = status


def lock_users(db: Session, *user_ids: int) -> None:
    # Lock before a conditional write so PostgreSQL sees fresh related states.
    # All callers lock users in ascending order before locking schools/services.
    db.execute(select(User.id).where(User.id.in_(user_ids)).order_by(User.id).with_for_update()).all()


def actor_allowed(actor_id: int, roles: tuple[Role, ...]):
    actor = aliased(User)
    return select(actor.id).where(actor.id == actor_id, actor.is_active.is_(True), actor.role.in_(roles)).exists()


def explain_actor(db: Session, actor_id: int, roles: tuple[Role, ...]) -> None:
    """Called after rollback, not as the authorization for a write."""
    actor = db.get(User, actor_id, populate_existing=True)
    if actor is None or not actor.is_active:
        raise DomainError('ACCOUNT_UNAVAILABLE', 401)
    if actor.role not in roles:
        raise DomainError('ADMIN_REQUIRED' if roles == (Role.ADMIN,) else 'ROLE_NOT_ALLOWED', 403)


def unique_violation(exc, constraint: str, sqlite_message: str) -> bool:
    orig = exc.orig
    return (getattr(orig, 'sqlstate', None) == '23505' and
            getattr(getattr(orig, 'diag', None), 'constraint_name', None) == constraint) or str(orig) == sqlite_message
