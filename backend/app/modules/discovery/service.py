from datetime import date
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.core.domain import DomainError, explain_actor
from app.core.operations import transaction, lock_school, scope, insert_if, update_if, audit
from app.modules.schools.models import School, SchoolStatus
from app.modules.schools.service import PROVIDER_ROLES, get_school, school_access
from app.modules.discovery.models import Discovery
from app.modules.discovery.schemas import DiscoveryWrite, DecisionWrite, DiscoveryView, DiscoveryResponse
from app.modules.schools.schemas import SchoolResponse


def get_view(db: Session, actor_id: int, school_id: int):
    explain_actor(db, actor_id, PROVIDER_ROLES)
    school = get_school(db, actor_id, school_id)
    record = db.scalar(select(Discovery).where(Discovery.school_id == school_id).execution_options(populate_existing=True))
    return DiscoveryView(school=SchoolResponse.model_validate(school), discovery=DiscoveryResponse.model_validate(record) if record else None)


def prospect_scope(actor_id, school_id):
    return select(School.id).where(School.id == school_id, School.status == SchoolStatus.PROSPECT,
                                  school_access(actor_id, PROVIDER_ROLES)).exists()


def check(db, actor_id, school_id, expected):
    school = get_school(db, actor_id, school_id)
    if school.status != SchoolStatus.PROSPECT:
        raise DomainError('DISCOVERY_PROSPECT_REQUIRED', 409)
    record = db.scalar(select(Discovery).where(Discovery.school_id == school_id).execution_options(populate_existing=True))
    if (record.version if record else 0) != expected:
        raise DomainError('DISCOVERY_VERSION_CONFLICT', 409)
    return record


def conflict(db, actor_id, school_id, expected):
    db.rollback()
    explain_actor(db, actor_id, PROVIDER_ROLES)
    check(db, actor_id, school_id, expected)
    raise DomainError('DISCOVERY_CONDITIONS_CHANGED', 409)


def save(db: Session, actor_id: int, school_id: int, data: DiscoveryWrite):
    with transaction(db):
        lock_school(db, actor_id, school_id)
        record = check(db, actor_id, school_id, data.expected_version)
        values = data.model_dump(exclude={'expected_version'})
        allowed = prospect_scope(actor_id, school_id)
        if record is None:
            item_id = insert_if(db, Discovery, dict(school_id=school_id, **values, decision='PENDING', decision_reason='', follow_up_date=None,
                         owner_id=actor_id, updated_by=actor_id, version=1), allowed,
                         ~select(Discovery.id).where(Discovery.school_id == school_id).exists())
        else:
            # A changed assessment invalidates the previous non-final decision.
            item_id = update_if(db, Discovery, record.id, dict(**values, updated_by=actor_id, updated_at=func.now(),
                         decision='PENDING', decision_reason='', follow_up_date=None, version=data.expected_version+1),
                         Discovery.version == data.expected_version, allowed)
        if item_id is None:
            conflict(db, actor_id, school_id, data.expected_version)
        audit(db, actor_id, school_id, 'DISCOVERY_SAVED', 'school_discovery', item_id, version=data.expected_version+1)
        result = get_view(db, actor_id, school_id)
    return result


def decide(db: Session, actor_id: int, school_id: int, data: DecisionWrite):
    with transaction(db):
        lock_school(db, actor_id, school_id)
        record = check(db, actor_id, school_id, data.expected_version)
        if record is None:
            raise DomainError('DISCOVERY_REQUIRED', 409)
        if data.follow_up_date and data.follow_up_date < date.today():
            raise DomainError('DISCOVERY_FOLLOW_UP_IN_PAST', 422)
        if data.decision == 'QUALIFIED' and not all(getattr(record, f).strip() for f in ('promoter_objectives','needs','constraints','scope_fit')):
            raise DomainError('DISCOVERY_ASSESSMENT_INCOMPLETE', 409)
        item_id = update_if(db, Discovery, record.id, dict(decision=data.decision, decision_reason=data.reason, follow_up_date=data.follow_up_date,
                      version=data.expected_version+1, updated_by=actor_id, updated_at=func.now()),
                      Discovery.version == data.expected_version, prospect_scope(actor_id, school_id))
        if item_id is None:
            conflict(db, actor_id, school_id, data.expected_version)
        if data.decision == 'QUALIFIED':
            qualified = update_if(db, School, school_id, dict(status=SchoolStatus.QUALIFIED, updated_at=func.now()),
                                School.status == SchoolStatus.PROSPECT, school_access(actor_id, PROVIDER_ROLES),
                                select(Discovery.id).where(Discovery.id == item_id, Discovery.school_id == school_id,
                                   Discovery.decision == 'QUALIFIED', Discovery.version == data.expected_version+1).exists())
            if qualified is None:
                conflict(db, actor_id, school_id, data.expected_version)
            audit(db, actor_id, school_id, 'SCHOOL_QUALIFIED', 'school', school_id, **{'from':'PROSPECT','to':'QUALIFIED'})
        audit(db, actor_id, school_id, 'DISCOVERY_DECISION_RECORDED', 'school_discovery', item_id,
              decision=data.decision, version=data.expected_version+1)
        result = get_view(db, actor_id, school_id)
    return result
