from sqlalchemy import select, func, or_
from app.core.domain import DomainError, explain_actor, actor_allowed
from app.core.operations import transaction, lock_school, scope, insert_if, update_if, failed, audit, target_allowed, explain_target
from app.modules.auth.models import Role
from app.modules.engagement.models import ParentCase, CaseStatus, Priority, PTAMeeting, PTAAction
from app.modules.engagement.schemas import CaseResponse, MeetingResponse, ActionResponse
from app.modules.schools.models import School
from app.modules.schools.service import ALL_ROLES, PROVIDER_ROLES, school_access, get_school


def list_cases(db, actor_id, school_id=None, status=None):
    stmt = select(ParentCase).join(School).where(school_access(actor_id))
    if school_id is not None:
        stmt = stmt.where(School.id == school_id)
    if status is not None:
        stmt = stmt.where(ParentCase.status == status)
    return list(db.scalars(stmt.order_by(ParentCase.id.desc())))


def case_school(db, actor_id, case_id):
    school_id = db.scalar(select(ParentCase.school_id).join(School).where(ParentCase.id == case_id, school_access(actor_id)))
    if school_id is None:
        raise DomainError('PARENT_CASE_NOT_FOUND', 404)
    return school_id


def create_case(db, actor_id, data):
    with transaction(db):
        lock_school(db, actor_id, data.school_id, ALL_ROLES)
        case_id = insert_if(db, ParentCase, data.model_dump() | {'created_by': actor_id}, scope(actor_id, data.school_id, ALL_ROLES))
        if case_id is None:
            db.rollback()
            explain_actor(db, actor_id, ALL_ROLES)
            get_school(db, actor_id, data.school_id)
            raise DomainError('CASE_CREATION_CONDITIONS_CHANGED', 409)
        audit(db, actor_id, data.school_id, 'PARENT_CASE_CREATED', 'parent_case', case_id)
        return CaseResponse.model_validate(db.get(ParentCase, case_id))


def assign_case(db, actor_id, case_id, data):
    with transaction(db):
        school_id = case_school(db, actor_id, case_id)
        lock_school(db, actor_id, school_id, extra_users=(data.assigned_to,))
        allowed = (CaseStatus.OPEN, CaseStatus.ASSIGNED)
        result = update_if(db, ParentCase, case_id, dict(assigned_to=data.assigned_to, status=CaseStatus.ASSIGNED), ParentCase.status.in_(allowed), scope(actor_id, school_id), target_allowed(data.assigned_to, school_id, PROVIDER_ROLES))
        if result is None:
            def diagnose(item):
                if item.status not in allowed:
                    raise DomainError(f'CASE_STATE_{item.status.value}', 409)
                explain_target(db, data.assigned_to, school_id, PROVIDER_ROLES)
            failed(db, actor_id, school_id, PROVIDER_ROLES, ParentCase, case_id, 'CASE', diagnose)
        audit(db, actor_id, school_id, 'PARENT_CASE_ASSIGNED', 'parent_case', case_id, assigned_to=data.assigned_to)
        return CaseResponse.model_validate(db.get(ParentCase, case_id, populate_existing=True))


def change_case(db, actor_id, case_id, data):
    with transaction(db):
        school_id = case_school(db, actor_id, case_id)
        lock_school(db, actor_id, school_id)
        target = CaseStatus(data.status)
        expected = {CaseStatus.IN_PROGRESS: CaseStatus.ASSIGNED, CaseStatus.RESOLVED: CaseStatus.IN_PROGRESS, CaseStatus.CLOSED: CaseStatus.RESOLVED}[target]
        values = {'status': target}
        conditions = [ParentCase.status == expected, scope(actor_id, school_id), ParentCase.assigned_to.is_not(None)]
        if target == CaseStatus.RESOLVED:
            values['resolution'] = data.resolution
        if target == CaseStatus.CLOSED:
            values['closed_at'] = func.now()
            conditions.append(ParentCase.resolution.is_not(None))
        result = update_if(db, ParentCase, case_id, values, *conditions)
        if result is None:
            def diagnose(item):
                if item.status != expected:
                    raise DomainError(f'CASE_STATE_{item.status.value}', 409)
                if item.assigned_to is None:
                    raise DomainError('CASE_ASSIGNEE_REQUIRED', 409)
                if target == CaseStatus.CLOSED and not item.resolution:
                    raise DomainError('CASE_RESOLUTION_REQUIRED', 409)
            failed(db, actor_id, school_id, PROVIDER_ROLES, ParentCase, case_id, 'CASE', diagnose)
        audit(db, actor_id, school_id, f'PARENT_CASE_{target.value}', 'parent_case', case_id)
        return CaseResponse.model_validate(db.get(ParentCase, case_id, populate_existing=True))


def escalate_case(db, actor_id, case_id, data):
    with transaction(db):
        school_id = case_school(db, actor_id, case_id)
        lock_school(db, actor_id, school_id)
        allowed = (CaseStatus.OPEN, CaseStatus.ASSIGNED, CaseStatus.IN_PROGRESS)
        result = update_if(db, ParentCase, case_id, dict(escalated=True, escalation_reason=data.reason, priority=Priority.HIGH), ParentCase.status.in_(allowed), ParentCase.escalated.is_(False), scope(actor_id, school_id))
        if result is None:
            def diagnose(item):
                if item.status not in allowed:
                    raise DomainError(f'CASE_STATE_{item.status.value}', 409)
                if item.escalated:
                    raise DomainError('CASE_ALREADY_ESCALATED', 409)
            failed(db, actor_id, school_id, PROVIDER_ROLES, ParentCase, case_id, 'CASE', diagnose)
        audit(db, actor_id, school_id, 'PARENT_CASE_ESCALATED', 'parent_case', case_id)
        return CaseResponse.model_validate(db.get(ParentCase, case_id, populate_existing=True))


def list_meetings(db, actor_id, school_id=None):
    stmt = select(PTAMeeting).join(School).where(school_access(actor_id))
    if school_id is not None:
        stmt = stmt.where(School.id == school_id)
    return list(db.scalars(stmt.order_by(PTAMeeting.meeting_date.desc(), PTAMeeting.id.desc())))


def create_meeting(db, actor_id, data):
    with transaction(db):
        lock_school(db, actor_id, data.school_id, ALL_ROLES)
        meeting_id = insert_if(db, PTAMeeting, data.model_dump() | {'created_by': actor_id}, scope(actor_id, data.school_id, ALL_ROLES))
        if meeting_id is None:
            db.rollback()
            explain_actor(db, actor_id, ALL_ROLES)
            get_school(db, actor_id, data.school_id)
            raise DomainError('MEETING_CREATION_CONDITIONS_CHANGED', 409)
        audit(db, actor_id, data.school_id, 'PTA_MEETING_CREATED', 'pta_meeting', meeting_id)
        return MeetingResponse.model_validate(db.get(PTAMeeting, meeting_id))


def meeting_school(db, actor_id, meeting_id):
    school_id = db.scalar(select(PTAMeeting.school_id).join(School).where(PTAMeeting.id == meeting_id, school_access(actor_id)))
    if school_id is None:
        raise DomainError('PTA_MEETING_NOT_FOUND', 404)
    return school_id


def list_actions(db, actor_id, meeting_id):
    meeting_school(db, actor_id, meeting_id)
    return list(db.scalars(select(PTAAction).join(PTAMeeting).join(School).where(PTAAction.meeting_id == meeting_id, school_access(actor_id)).order_by(PTAAction.due_date, PTAAction.id)))


def create_action(db, actor_id, meeting_id, data):
    with transaction(db):
        school_id = meeting_school(db, actor_id, meeting_id)
        lock_school(db, actor_id, school_id, ALL_ROLES, extra_users=(data.assigned_to,))
        date_valid = select(PTAMeeting.id).where(PTAMeeting.id == meeting_id, PTAMeeting.meeting_date <= data.due_date).exists()
        action_id = insert_if(db, PTAAction, data.model_dump() | {'meeting_id': meeting_id}, scope(actor_id, school_id, ALL_ROLES), date_valid, target_allowed(data.assigned_to, school_id, ALL_ROLES))
        if action_id is None:
            db.rollback()
            explain_actor(db, actor_id, ALL_ROLES)
            meeting_school(db, actor_id, meeting_id)
            if db.get(PTAMeeting, meeting_id).meeting_date > data.due_date:
                raise DomainError('ACTION_DUE_BEFORE_MEETING', 409)
            explain_target(db, data.assigned_to, school_id, ALL_ROLES)
            raise DomainError('ACTION_CREATION_CONDITIONS_CHANGED', 409)
        audit(db, actor_id, school_id, 'PTA_ACTION_CREATED', 'pta_action', action_id)
        return ActionResponse.model_validate(db.get(PTAAction, action_id))


def complete_action(db, actor_id, action_id):
    with transaction(db):
        school_id = db.scalar(select(PTAMeeting.school_id).join(PTAAction).join(School).where(PTAAction.id == action_id, school_access(actor_id)))
        if school_id is None:
            raise DomainError('PTA_ACTION_NOT_FOUND', 404)
        lock_school(db, actor_id, school_id, ALL_ROLES)
        result = update_if(db, PTAAction, action_id, dict(completed=True, completed_at=func.now()), PTAAction.completed.is_(False), scope(actor_id, school_id, ALL_ROLES), or_(actor_allowed(actor_id, PROVIDER_ROLES), PTAAction.assigned_to == actor_id))
        if result is None:
            def diagnose(item):
                if item.completed:
                    raise DomainError('PTA_ACTION_ALREADY_COMPLETED', 409)
                if item.assigned_to != actor_id and not db.scalar(select(actor_allowed(actor_id, PROVIDER_ROLES))):
                    raise DomainError('PTA_ACTION_ASSIGNEE_REQUIRED', 403)
            failed(db, actor_id, school_id, ALL_ROLES, PTAAction, action_id, 'PTA_ACTION', diagnose)
        audit(db, actor_id, school_id, 'PTA_ACTION_COMPLETED', 'pta_action', action_id)
        return ActionResponse.model_validate(db.get(PTAAction, action_id, populate_existing=True))
