from datetime import date
from sqlalchemy import select, func
from app.core.domain import DomainError, explain_actor
from app.core.operations import transaction, lock_school, scope, insert_if, update_if, failed, audit, target_allowed, explain_target
from app.modules.agreements.models import Agreement, AgreementService, AgreementStatus
from app.modules.compliance.models import ComplianceTask, Evidence, TaskStatus, EvidenceStatus
from app.modules.compliance.schemas import TaskResponse, EvidenceResponse
from app.modules.schools.models import School, SchoolStatus
from app.modules.schools.service import PROVIDER_ROLES, ALL_ROLES, school_access, get_school


def parent_query():
    return select(Agreement.id, Agreement.school_id).select_from(AgreementService).join(Agreement).join(School)


def task_query():
    return select(ComplianceTask, Agreement.id, Agreement.school_id).select_from(ComplianceTask).join(AgreementService, ComplianceTask.agreement_service_id == AgreementService.id).join(Agreement, AgreementService.agreement_id == Agreement.id).join(School, Agreement.school_id == School.id)


def task_response(task, agreement_id, school_id):
    return TaskResponse(**{name: getattr(task, name) for name in TaskResponse.model_fields if name not in ('agreement_id', 'school_id', 'is_overdue')}, agreement_id=agreement_id, school_id=school_id, is_overdue=task.due_date < date.today() and task.status != TaskStatus.COMPLETED)


def list_tasks(db, actor_id, school_id=None, status=None, due_from=None, due_to=None, overdue=False):
    stmt = task_query().where(school_access(actor_id))
    if school_id is not None:
        stmt = stmt.where(School.id == school_id)
    if status is not None:
        stmt = stmt.where(ComplianceTask.status == status)
    if due_from is not None:
        stmt = stmt.where(ComplianceTask.due_date >= due_from)
    if due_to is not None:
        stmt = stmt.where(ComplianceTask.due_date <= due_to)
    if overdue:
        stmt = stmt.where(ComplianceTask.due_date < date.today(), ComplianceTask.status != TaskStatus.COMPLETED)
    return [task_response(*row) for row in db.execute(stmt.order_by(ComplianceTask.due_date, ComplianceTask.id))]


def task_context(db, actor_id, task_id):
    row = db.execute(task_query().where(ComplianceTask.id == task_id, school_access(actor_id))).first()
    if not row:
        raise DomainError('COMPLIANCE_TASK_NOT_FOUND', 404)
    return row


def approved_parent(agreement_id, school_id):
    return select(Agreement.id).where(Agreement.id == agreement_id, Agreement.school_id == school_id, Agreement.status == AgreementStatus.APPROVED).exists()


def delivery_school(school_id):
    return select(School.id).where(School.id == school_id, School.status.in_((SchoolStatus.ONBOARDING, SchoolStatus.ACTIVE))).exists()


def explain_parent(db, agreement_id, school_id):
    agreement = db.get(Agreement, agreement_id, populate_existing=True)
    if agreement is None or agreement.status != AgreementStatus.APPROVED:
        raise DomainError('AGREEMENT_NOT_APPROVED', 409)
    school = db.get(School, school_id, populate_existing=True)
    if school.status not in (SchoolStatus.ONBOARDING, SchoolStatus.ACTIVE):
        raise DomainError(f'SCHOOL_DELIVERY_STATE_{school.status.value}', 409)
    return agreement


def create_task(db, actor_id, data):
    with transaction(db):
        row = db.execute(parent_query().where(AgreementService.id == data.agreement_service_id, school_access(actor_id))).first()
        if not row:
            raise DomainError('AGREEMENT_SERVICE_NOT_FOUND', 404)
        agreement_id, school_id = row
        lock_school(db, actor_id, school_id, extra_users=(data.assigned_to,))
        dates = select(Agreement.id).where(Agreement.id == agreement_id, Agreement.start_date <= data.due_date, Agreement.end_date >= data.due_date).exists()
        task_id = insert_if(db, ComplianceTask, data.model_dump(), scope(actor_id, school_id), approved_parent(agreement_id, school_id), delivery_school(school_id), dates, target_allowed(data.assigned_to, school_id, ALL_ROLES))
        if task_id is None:
            db.rollback()
            explain_actor(db, actor_id, PROVIDER_ROLES)
            get_school(db, actor_id, school_id)
            agreement = explain_parent(db, agreement_id, school_id)
            if not agreement.start_date <= data.due_date <= agreement.end_date:
                raise DomainError('TASK_DUE_DATE_OUTSIDE_AGREEMENT', 409)
            explain_target(db, data.assigned_to, school_id, ALL_ROLES)
            raise DomainError('TASK_CREATION_CONDITIONS_CHANGED', 409)
        audit(db, actor_id, school_id, 'COMPLIANCE_TASK_CREATED', 'compliance_task', task_id)
        return task_response(db.get(ComplianceTask, task_id), agreement_id, school_id)


def change_task(db, actor_id, task_id, data):
    with transaction(db):
        task, agreement_id, school_id = task_context(db, actor_id, task_id)
        lock_school(db, actor_id, school_id)
        target = TaskStatus(data.status)
        expected = (TaskStatus.PENDING,) if target == TaskStatus.IN_PROGRESS else (TaskStatus.PENDING, TaskStatus.IN_PROGRESS)
        conditions = [ComplianceTask.status.in_(expected), approved_parent(agreement_id, school_id), delivery_school(school_id), scope(actor_id, school_id)]
        if target == TaskStatus.COMPLETED:
            conditions.append(ComplianceTask.requires_evidence.is_(False))
        result = update_if(db, ComplianceTask, task_id, dict(status=target, completed_at=func.now() if target == TaskStatus.COMPLETED else None), *conditions)
        if result is None:
            def diagnose(item):
                explain_parent(db, agreement_id, school_id)
                if item.status not in expected:
                    raise DomainError(f'TASK_STATE_{item.status.value}', 409)
                if target == TaskStatus.COMPLETED and item.requires_evidence:
                    raise DomainError('APPROVED_EVIDENCE_REQUIRED', 409)
            failed(db, actor_id, school_id, PROVIDER_ROLES, ComplianceTask, task_id, 'TASK', diagnose)
        audit(db, actor_id, school_id, f'TASK_{target.value}', 'compliance_task', task_id)
        return task_response(db.get(ComplianceTask, task_id, populate_existing=True), agreement_id, school_id)


def list_evidence(db, actor_id, task_id=None, school_id=None, status=None):
    stmt = select(Evidence).join(ComplianceTask).join(AgreementService).join(Agreement).join(School).where(school_access(actor_id))
    if task_id is not None:
        stmt = stmt.where(Evidence.task_id == task_id)
    if school_id is not None:
        stmt = stmt.where(School.id == school_id)
    if status is not None:
        stmt = stmt.where(Evidence.status == status)
    return list(db.scalars(stmt.order_by(Evidence.id.desc())))


def submit_evidence(db, actor_id, task_id, data):
    content = data.decoded()
    with transaction(db):
        task, agreement_id, school_id = task_context(db, actor_id, task_id)
        lock_school(db, actor_id, school_id, ALL_ROLES)
        allowed_states = (TaskStatus.PENDING, TaskStatus.IN_PROGRESS)
        result = update_if(db, ComplianceTask, task_id, dict(status=TaskStatus.UNDER_REVIEW), ComplianceTask.status.in_(allowed_states), ComplianceTask.requires_evidence.is_(True), approved_parent(agreement_id, school_id), delivery_school(school_id), scope(actor_id, school_id, ALL_ROLES))
        if result is None:
            def diagnose(item):
                explain_parent(db, agreement_id, school_id)
                if item.status not in allowed_states:
                    raise DomainError(f'TASK_STATE_{item.status.value}', 409)
                if not item.requires_evidence:
                    raise DomainError('EVIDENCE_NOT_REQUIRED', 409)
            failed(db, actor_id, school_id, ALL_ROLES, ComplianceTask, task_id, 'TASK', diagnose)
        evidence_id = insert_if(db, Evidence, dict(task_id=task_id, uploaded_by=actor_id, original_filename=data.original_filename, content_type=data.content_type, content=content, size_bytes=len(content)), scope(actor_id, school_id, ALL_ROLES), select(ComplianceTask.id).where(ComplianceTask.id == task_id, ComplianceTask.status == TaskStatus.UNDER_REVIEW).exists())
        if evidence_id is None:
            failed(db, actor_id, school_id, ALL_ROLES, ComplianceTask, task_id, 'TASK')
        audit(db, actor_id, school_id, 'EVIDENCE_SUBMITTED', 'evidence', evidence_id, task_id=task_id)
        return EvidenceResponse.model_validate(db.get(Evidence, evidence_id))


def evidence_context(db, actor_id, evidence_id):
    row = db.execute(select(Evidence, Agreement.id, Agreement.school_id).select_from(Evidence).join(ComplianceTask, Evidence.task_id == ComplianceTask.id).join(AgreementService, ComplianceTask.agreement_service_id == AgreementService.id).join(Agreement, AgreementService.agreement_id == Agreement.id).join(School, Agreement.school_id == School.id).where(Evidence.id == evidence_id, school_access(actor_id))).first()
    if not row:
        raise DomainError('EVIDENCE_NOT_FOUND', 404)
    return row


def review_evidence(db, actor_id, evidence_id, data):
    with transaction(db):
        evidence, agreement_id, school_id = evidence_context(db, actor_id, evidence_id)
        task_id = evidence.task_id
        lock_school(db, actor_id, school_id)
        parent_task = select(ComplianceTask.id).where(ComplianceTask.id == task_id, ComplianceTask.status == TaskStatus.UNDER_REVIEW).exists()
        target = EvidenceStatus(data.status)
        result = update_if(db, Evidence, evidence_id, dict(status=target, reviewed_by=actor_id, reviewed_at=func.now(), review_reason=data.review_reason), Evidence.task_id == task_id, Evidence.status == EvidenceStatus.PENDING, parent_task, approved_parent(agreement_id, school_id), delivery_school(school_id), scope(actor_id, school_id))
        if result is None:
            def diagnose(item):
                if item.status != EvidenceStatus.PENDING:
                    raise DomainError(f'EVIDENCE_ALREADY_{item.status.value}', 409)
                explain_parent(db, agreement_id, school_id)
                task = db.get(ComplianceTask, task_id, populate_existing=True)
                if task.status != TaskStatus.UNDER_REVIEW:
                    raise DomainError(f'TASK_STATE_{task.status.value}', 409)
            failed(db, actor_id, school_id, PROVIDER_ROLES, Evidence, evidence_id, 'EVIDENCE', diagnose)
        task_status = TaskStatus.COMPLETED if target == EvidenceStatus.APPROVED else TaskStatus.IN_PROGRESS
        changed = update_if(db, ComplianceTask, task_id, dict(status=task_status, completed_at=func.now() if task_status == TaskStatus.COMPLETED else None), ComplianceTask.status == TaskStatus.UNDER_REVIEW, select(Evidence.id).where(Evidence.id == evidence_id, Evidence.task_id == task_id, Evidence.status == target).exists(), approved_parent(agreement_id, school_id), delivery_school(school_id), scope(actor_id, school_id))
        if changed is None:
            failed(db, actor_id, school_id, PROVIDER_ROLES, ComplianceTask, task_id, 'TASK')
        audit(db, actor_id, school_id, f'EVIDENCE_{target.value}', 'evidence', evidence_id, task_id=task_id, review_reason=data.review_reason)
        audit(db, actor_id, school_id, f'TASK_{task_status.value}', 'compliance_task', task_id)
        return EvidenceResponse.model_validate(db.get(Evidence, evidence_id, populate_existing=True))


def download(db, actor_id, evidence_id):
    evidence, _, _ = evidence_context(db, actor_id, evidence_id)
    return evidence.original_filename, evidence.content
