"""Shared transaction and school-scope rules; domain services own state transitions."""
from contextlib import contextmanager
from sqlalchemy import select, insert, literal, update
from sqlalchemy.orm import Session
from app.core.domain import DomainError, explain_actor, lock_users
from app.modules.schools.models import School
from app.modules.schools.service import school_access, get_school, PROVIDER_ROLES
from app.modules.audit.service import record_audit
from app.modules.auth.models import User, Role


@contextmanager
def transaction(db: Session):
    try:
        yield
        db.commit()
    except Exception:
        db.rollback()
        raise


def lock_school(db, actor_id, school_id, roles=PROVIDER_ROLES, extra_users=()):
    lock_users(db, actor_id, *extra_users)
    db.execute(select(School.id).where(School.id == school_id).with_for_update()).all()
    explain_actor(db, actor_id, roles)
    return get_school(db, actor_id, school_id)


def scope(actor_id, school_id, roles=PROVIDER_ROLES):
    return select(School.id).where(School.id == school_id, school_access(actor_id, roles)).exists()


def failed(db, actor_id, school_id, roles, model, item_id, prefix, diagnose=None):
    db.rollback()
    explain_actor(db, actor_id, roles)
    get_school(db, actor_id, school_id)
    item = db.get(model, item_id, populate_existing=True)
    if item is None:
        raise DomainError(f'{prefix}_NOT_FOUND', 404)
    if diagnose:
        diagnose(item)
    status = getattr(item, 'status', None)
    if status is not None:
        raise DomainError(f'{prefix}_STATE_{status.value}', 409)
    raise DomainError(f'{prefix}_CONDITIONS_CHANGED', 409)


def insert_if(db, model, values, *conditions):
    # Typed literals ensure enums, Decimal, Date and bytes bind correctly.
    source = select(*(literal(value, type_=model.__table__.c[name].type) for name, value in values.items())).where(*conditions)
    return db.execute(insert(model).from_select(list(values), source).returning(model.id)).scalar_one_or_none()


def update_if(db, model, item_id, values, *conditions):
    return db.execute(update(model).where(model.id == item_id, *conditions).values(**values).returning(model.id)).scalar_one_or_none()


def target_allowed(user_id, school_id, roles):
    return select(User.id).where(User.id == user_id, User.role.in_(roles), User.is_active.is_(True), scope(user_id, school_id, roles)).exists()


def explain_target(db, user_id, school_id, roles):
    user = db.get(User, user_id, populate_existing=True)
    if not user:
        raise DomainError('ASSIGNEE_NOT_FOUND', 404)
    if not user.is_active:
        raise DomainError('ASSIGNEE_INACTIVE', 409)
    if user.role not in roles or not db.scalar(select(School.id).where(School.id == school_id, school_access(user_id, roles))):
        raise DomainError('ASSIGNEE_NOT_ALLOWED', 409)


def audit(db, actor_id, school_id, action, entity_type, entity_id, **details):
    record_audit(db, actor_id=actor_id, school_id=school_id, action=action, entity_type=entity_type, entity_id=entity_id, details=details)
