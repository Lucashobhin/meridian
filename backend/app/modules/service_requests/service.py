"""Independent request lifecycle. Existing business modules are not modified."""
from datetime import date

from sqlalchemy import func, select

from app.core.domain import DomainError, explain_actor
from app.core.operations import (
    audit, explain_target, failed, insert_if, lock_school, scope,
    target_allowed, transaction, update_if,
)
from app.modules.agreements.models import Agreement, AgreementService, AgreementStatus
from app.modules.schools.models import School, SchoolStatus
from app.modules.schools.service import ALL_ROLES, PROVIDER_ROLES, get_school, school_access
from app.modules.service_requests.models import RequestStatus, ServiceRequest
from app.modules.service_requests.schemas import RequestResponse


def query():
    return (select(ServiceRequest, Agreement.school_id, Agreement.id, AgreementService.service_name)
            .join(AgreementService, ServiceRequest.agreement_service_id == AgreementService.id)
            .join(Agreement, AgreementService.agreement_id == Agreement.id)
            .join(School, Agreement.school_id == School.id))


def response(row):
    item, school_id, agreement_id, service_name = row
    return RequestResponse(
        **{key: getattr(item, key) for key in RequestResponse.model_fields
           if key not in ('school_id', 'agreement_id', 'service_name', 'is_overdue')},
        school_id=school_id,
        agreement_id=agreement_id,
        service_name=service_name,
        is_overdue=(item.due_date is not None and item.due_date < date.today()
                    and item.status in (RequestStatus.ASSIGNED, RequestStatus.IN_PROGRESS)),
    )


def context(db, actor_id, request_id):
    row = db.execute(query().where(ServiceRequest.id == request_id, school_access(actor_id))
                     .execution_options(populate_existing=True)).first()
    if row is None:
        raise DomainError('SERVICE_REQUEST_NOT_FOUND', 404)
    return row


def list_requests(db, actor_id, school_id=None, status=None, offset=0, limit=200):
    stmt = query().where(school_access(actor_id))
    if school_id is not None:
        stmt = stmt.where(School.id == school_id)
    if status is not None:
        stmt = stmt.where(ServiceRequest.status == status)
    return [response(row) for row in db.execute(stmt.order_by(ServiceRequest.id.desc()).offset(offset).limit(limit))]


def parent(db, actor_id, service_id):
    row = db.execute(select(Agreement.id, Agreement.school_id)
                     .select_from(AgreementService).join(Agreement).join(School)
                     .where(AgreementService.id == service_id, school_access(actor_id))).first()
    if row is None:
        raise DomainError('AGREEMENT_SERVICE_NOT_FOUND', 404)
    return row


def eligible(service_id, agreement_id, school_id, today):
    return (select(AgreementService.id).join(Agreement).join(School)
            .where(AgreementService.id == service_id, Agreement.id == agreement_id,
                   Agreement.school_id == school_id, Agreement.status == AgreementStatus.APPROVED,
                   Agreement.start_date <= today, Agreement.end_date >= today,
                   School.status.in_((SchoolStatus.ONBOARDING, SchoolStatus.ACTIVE)))
            .exists())


def create_request(db, actor_id, data):
    with transaction(db):
        agreement_id, school_id = parent(db, actor_id, data.agreement_service_id)
        lock_school(db, actor_id, school_id, ALL_ROLES)
        today = date.today()
        valid = eligible(data.agreement_service_id, agreement_id, school_id, today)
        item_id = insert_if(db, ServiceRequest,
                            data.model_dump() | {'created_by': actor_id},
                            scope(actor_id, school_id, ALL_ROLES), valid)
        if item_id is None:
            db.rollback()
            explain_actor(db, actor_id, ALL_ROLES)
            get_school(db, actor_id, school_id)
            parent(db, actor_id, data.agreement_service_id)
            if not db.scalar(select(valid)):
                raise DomainError('SERVICE_REQUEST_CONTRACT_NOT_ELIGIBLE', 409)
            raise DomainError('SERVICE_REQUEST_CREATION_CONDITIONS_CHANGED', 409)
        audit(db, actor_id, school_id, 'SERVICE_REQUEST_CREATED', 'service_request', item_id,
              agreement_service_id=data.agreement_service_id)
        return response(context(db, actor_id, item_id))


def assign_request(db, actor_id, request_id, data):
    with transaction(db):
        _, school_id, _, _ = context(db, actor_id, request_id)
        lock_school(db, actor_id, school_id, PROVIDER_ROLES, extra_users=(data.assigned_to,))
        # A deadline may be overdue for historical requests, but cannot precede intake.
        deadline_valid = func.date(ServiceRequest.created_at) <= data.due_date
        result = update_if(
            db, ServiceRequest, request_id,
            {'assigned_to': data.assigned_to, 'due_date': data.due_date, 'status': RequestStatus.ASSIGNED},
            ServiceRequest.status.in_((RequestStatus.OPEN, RequestStatus.ASSIGNED)),
            scope(actor_id, school_id), target_allowed(data.assigned_to, school_id, PROVIDER_ROLES),
            deadline_valid,
        )
        if result is None:
            def diagnose(item):
                if item.status not in (RequestStatus.OPEN, RequestStatus.ASSIGNED):
                    return
                explain_target(db, data.assigned_to, school_id, PROVIDER_ROLES)
                if data.due_date < item.created_at.date():
                    raise DomainError('SERVICE_REQUEST_DUE_BEFORE_CREATION', 409)
            failed(db, actor_id, school_id, PROVIDER_ROLES, ServiceRequest, request_id, 'SERVICE_REQUEST', diagnose)
        audit(db, actor_id, school_id, 'SERVICE_REQUEST_ASSIGNED', 'service_request', request_id,
              assigned_to=data.assigned_to, due_date=data.due_date.isoformat())
        return response(context(db, actor_id, request_id))


def transition_request(db, actor_id, request_id, data):
    with transaction(db):
        _, school_id, _, _ = context(db, actor_id, request_id)
        lock_school(db, actor_id, school_id, PROVIDER_ROLES)
        target = RequestStatus(data.status)
        expected = {RequestStatus.IN_PROGRESS: RequestStatus.ASSIGNED,
                    RequestStatus.RESOLVED: RequestStatus.IN_PROGRESS,
                    RequestStatus.CLOSED: RequestStatus.RESOLVED}[target]
        conditions = [ServiceRequest.status == expected, scope(actor_id, school_id),
                      ServiceRequest.assigned_to.is_not(None), ServiceRequest.due_date.is_not(None)]
        values = {'status': target}
        if target == RequestStatus.RESOLVED:
            values['resolution'] = data.resolution
        if target == RequestStatus.CLOSED:
            values['closed_at'] = func.now()
            conditions.append(ServiceRequest.resolution.is_not(None))
        result = update_if(db, ServiceRequest, request_id, values, *conditions)
        if result is None:
            failed(db, actor_id, school_id, PROVIDER_ROLES, ServiceRequest, request_id, 'SERVICE_REQUEST')
        audit(db, actor_id, school_id, f'SERVICE_REQUEST_{target.value}', 'service_request', request_id,
              previous_status=expected.value)
        return response(context(db, actor_id, request_id))
