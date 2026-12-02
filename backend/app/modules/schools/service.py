from sqlalchemy import func, insert, literal, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.domain import DomainError, actor_allowed, explain_actor, lock_users, unique_violation
from app.modules.audit.service import record_audit
from app.modules.auth.models import Role, User
from app.modules.schools.models import School, SchoolMembership, SchoolStatus
from app.modules.schools.schemas import SchoolCreate
from app.modules.discovery.models import Discovery

PROVIDER_ROLES = (Role.ADMIN, Role.MANAGER)
ALL_ROLES = (*PROVIDER_ROLES, Role.SCHOOL_ADMIN)


def school_access(actor_id: int, roles: tuple[Role, ...] = ALL_ROLES):
    """SQL predicate correlated to School; reuse in operational queries."""
    member = select(SchoolMembership.id).where(
        SchoolMembership.school_id == School.id,
        SchoolMembership.user_id == actor_id,
    ).correlate(School).exists()
    scoped_roles = tuple(role for role in roles if role != Role.ADMIN)
    return or_(actor_allowed(actor_id, (Role.ADMIN,)) if Role.ADMIN in roles else False,
               actor_allowed(actor_id, scoped_roles) & member)


def list_schools(db: Session, actor_id: int, search: str | None, offset: int, limit: int):
    stmt = select(School).where(school_access(actor_id))
    if search:
        stmt = stmt.where(or_(School.name.icontains(search, autoescape=True),
                              School.city.icontains(search, autoescape=True)))
    return list(db.scalars(stmt.order_by(School.id.desc()).offset(offset).limit(limit)))


def get_school(db: Session, actor_id: int, school_id: int) -> School:
    school = db.scalar(select(School).where(School.id == school_id, school_access(actor_id)))
    if school is None:
        raise DomainError('SCHOOL_NOT_FOUND', 404)
    return school


def create_school(db: Session, actor_id: int, data: SchoolCreate, *, commit: bool = True) -> School:
    values = data.model_dump()
    values['stage'] = data.stage.value
    values['contact_email'] = data.contact_email.lower()
    try:
        lock_users(db, actor_id)
        source = select(*(literal(value) for value in values.values())).where(actor_allowed(actor_id, PROVIDER_ROLES))
        school_id = db.execute(insert(School).from_select(list(values), source).returning(School.id)).scalar_one_or_none()
        if school_id is None:
            db.rollback()
            explain_actor(db, actor_id, PROVIDER_ROLES)
            raise DomainError('AUTHORIZATION_CHANGED', 409)
        # The actor is locked until commit, so the role cannot change here.
        role = db.scalar(select(User.role).where(User.id == actor_id))
        if role == Role.MANAGER:
            membership_id = db.execute(insert(SchoolMembership).values(school_id=school_id, user_id=actor_id).returning(SchoolMembership.id)).scalar_one()
            record_audit(db, actor_id=actor_id, school_id=school_id, action='MEMBERSHIP_ASSIGNED', entity_type='school_membership', entity_id=membership_id, details={'user_id': actor_id})
        record_audit(db, actor_id=actor_id, school_id=school_id, action='SCHOOL_CREATED', entity_type='school', entity_id=school_id)
        if commit:
            db.commit()
    except Exception:
        db.rollback()
        raise
    return db.get(School, school_id)


def qualify_school(db: Session, actor_id: int, school_id: int) -> School:
    try:
        lock_users(db, actor_id)
        db.execute(select(School.id).where(School.id == school_id).with_for_update()).all()
        result = db.execute(update(School).where(
            School.id == school_id, School.status == SchoolStatus.PROSPECT,
            school_access(actor_id, PROVIDER_ROLES),
            ~select(Discovery.id).where(Discovery.school_id == school_id).exists(),
        ).values(status=SchoolStatus.QUALIFIED, updated_at=func.now()).returning(School.id)).scalar_one_or_none()
        if result is None:
            db.rollback()
            explain_actor(db, actor_id, PROVIDER_ROLES)
            school = get_school(db, actor_id, school_id)
            if school.status != SchoolStatus.PROSPECT:
                raise DomainError(f'SCHOOL_ALREADY_{school.status.value}', 409)
            if db.scalar(select(Discovery.id).where(Discovery.school_id == school_id)) is not None:
                raise DomainError('DISCOVERY_DECISION_REQUIRED', 409)
            raise DomainError('SCHOOL_QUALIFICATION_STATE_CHANGED', 409)
        record_audit(db, actor_id=actor_id, school_id=school_id, action='SCHOOL_QUALIFIED', entity_type='school', entity_id=school_id, details={'from': 'PROSPECT', 'to': 'QUALIFIED'})
        db.commit()
    except Exception:
        db.rollback()
        raise
    return db.get(School, school_id)


def list_assignees(db: Session, actor_id: int):
    return list(db.scalars(select(User).where(User.is_active.is_(True), User.role.in_((Role.MANAGER, Role.SCHOOL_ADMIN)), actor_allowed(actor_id, (Role.ADMIN,))).order_by(User.full_name, User.id)))


def list_memberships(db: Session, actor_id: int, school_id: int):
    get_school(db, actor_id, school_id)
    return list(db.scalars(select(SchoolMembership).where(SchoolMembership.school_id == school_id, actor_allowed(actor_id, (Role.ADMIN,))).order_by(SchoolMembership.id)))


def assign_member(db: Session, actor_id: int, school_id: int, user_id: int) -> SchoolMembership:
    try:
        # Lock the target as well: concurrent assignments to different schools
        # for a SCHOOL_ADMIN must serialize on that user's row.
        lock_users(db, actor_id, user_id)
        db.execute(select(School.id).where(School.id == school_id).with_for_update()).all()
        school_exists = select(School.id).where(School.id == school_id).exists()
        already_member = select(SchoolMembership.id).where(SchoolMembership.school_id == school_id, SchoolMembership.user_id == user_id).exists()
        other_school = select(SchoolMembership.id).where(SchoolMembership.user_id == user_id, SchoolMembership.school_id != school_id).exists()
        target_allowed = select(User.id).where(User.id == user_id, User.is_active.is_(True), or_(User.role == Role.MANAGER, (User.role == Role.SCHOOL_ADMIN) & ~other_school)).exists()
        source = select(literal(school_id), literal(user_id)).where(actor_allowed(actor_id, (Role.ADMIN,)), school_exists, target_allowed, ~already_member)
        membership_id = db.execute(insert(SchoolMembership).from_select(['school_id', 'user_id'], source).returning(SchoolMembership.id)).scalar_one_or_none()
        if membership_id is None:
            db.rollback()
            explain_actor(db, actor_id, (Role.ADMIN,))
            if db.get(School, school_id) is None:
                raise DomainError('SCHOOL_NOT_FOUND', 404)
            target = db.get(User, user_id, populate_existing=True)
            if target is None:
                raise DomainError('ASSIGNEE_NOT_FOUND', 404)
            if not target.is_active:
                raise DomainError('ASSIGNEE_INACTIVE', 409)
            if target.role not in (Role.MANAGER, Role.SCHOOL_ADMIN):
                raise DomainError('INVALID_ASSIGNEE_ROLE', 409)
            if db.scalar(select(SchoolMembership.id).where(SchoolMembership.school_id == school_id, SchoolMembership.user_id == user_id)) is not None:
                raise DomainError('MEMBERSHIP_ALREADY_EXISTS', 409)
            if target.role == Role.SCHOOL_ADMIN and db.scalar(select(SchoolMembership.id).where(SchoolMembership.user_id == user_id).limit(1)) is not None:
                raise DomainError('SCHOOL_ADMIN_ALREADY_ASSIGNED', 409)
            raise DomainError('MEMBERSHIP_STATE_CHANGED', 409)
        record_audit(db, actor_id=actor_id, school_id=school_id, action='MEMBERSHIP_ASSIGNED', entity_type='school_membership', entity_id=membership_id, details={'user_id': user_id})
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if unique_violation(exc, 'uq_school_membership', 'UNIQUE constraint failed: school_memberships.school_id, school_memberships.user_id'):
            raise DomainError('MEMBERSHIP_ALREADY_EXISTS', 409) from None
        raise
    except Exception:
        db.rollback()
        raise
    return db.get(SchoolMembership, membership_id)
