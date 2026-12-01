from sqlalchemy import select, insert, func
from app.core.domain import DomainError, explain_actor
from app.core.operations import lock_school, scope, insert_if, update_if, failed, audit
from app.modules.auth.models import Role
from app.modules.catalog.models import Package, PackageService, Service
from app.modules.agreements.models import Agreement, AgreementService, AgreementStatus
from app.modules.agreements.schemas import AgreementResponse, AgreementServiceResponse
from app.modules.onboarding.service import generate_milestones
from app.modules.schools.models import School, SchoolStatus
from app.modules.schools.service import school_access, get_school, PROVIDER_ROLES

ADMIN = (Role.ADMIN,)


def response(db, agreement):
    data = AgreementResponse.model_validate(agreement)
    data.services = [AgreementServiceResponse.model_validate(s) for s in db.scalars(select(AgreementService).where(AgreementService.agreement_id == agreement.id).order_by(AgreementService.id))]
    return data


def list_agreements(db, actor_id, school_id=None):
    stmt = select(Agreement).join(School).where(school_access(actor_id))
    if school_id is not None:
        stmt = stmt.where(Agreement.school_id == school_id)
    return [response(db, a) for a in db.scalars(stmt.order_by(Agreement.id.desc()))]


def get_agreement(db, actor_id, agreement_id):
    agreement = db.scalar(select(Agreement).join(School).where(Agreement.id == agreement_id, school_access(actor_id)))
    if agreement is None:
        raise DomainError('AGREEMENT_NOT_FOUND', 404)
    return response(db, agreement)


def create_agreement(db, actor_id, data):
    # Caller owns the commit (idempotency wrapper, or demo seed transaction).
    school = lock_school(db, actor_id, data.school_id)
    db.execute(select(Package.id).where(Package.id == data.package_id).with_for_update()).all()
    package = db.get(Package, data.package_id, populate_existing=True)
    if package is None:
        raise DomainError('PACKAGE_NOT_FOUND', 404)
    ids = list(db.scalars(select(PackageService.service_id).where(PackageService.package_id == data.package_id).order_by(PackageService.service_id)))
    db.execute(select(Service.id).where(Service.id.in_(ids)).order_by(Service.id).with_for_update()).all()
    services = list(db.scalars(select(Service).where(Service.id.in_(ids)).order_by(Service.id).execution_options(populate_existing=True)))
    qualified = select(School.id).where(School.id == data.school_id, School.status == SchoolStatus.QUALIFIED).exists()
    active = select(Package.id).where(Package.id == data.package_id, Package.is_active.is_(True)).exists()
    has_services = select(PackageService.id).where(PackageService.package_id == data.package_id).exists()
    inactive_services = select(PackageService.id).join(Service).where(PackageService.package_id == data.package_id, Service.is_active.is_(False)).exists()
    values = dict(school_id=data.school_id, package_id=data.package_id, package_name=package.name,
                  annual_fee=data.annual_fee if data.annual_fee is not None else package.annual_fee,
                  pricing_basis=package.pricing_basis, support_limits=data.support_limits or package.support_limits,
                  exclusions=data.exclusions or package.exclusions, start_date=data.start_date, end_date=data.end_date,
                  renewal_date=data.renewal_date or data.end_date, created_by=actor_id)
    aid = insert_if(db, Agreement, values, scope(actor_id, data.school_id), qualified, active, has_services, ~inactive_services)
    if aid is None:
        db.rollback()
        explain_actor(db, actor_id, PROVIDER_ROLES)
        school = get_school(db, actor_id, data.school_id)
        if school.status != SchoolStatus.QUALIFIED:
            raise DomainError(f'SCHOOL_NOT_QUALIFIED_{school.status.value}', 409)
        package = db.get(Package, data.package_id, populate_existing=True)
        if package is None:
            raise DomainError('PACKAGE_NOT_FOUND', 404)
        if not package.is_active:
            raise DomainError('PACKAGE_INACTIVE', 409)
        if not db.scalar(select(has_services)):
            raise DomainError('PACKAGE_HAS_NO_SERVICES', 409)
        if db.scalar(select(inactive_services)):
            raise DomainError('PACKAGE_SERVICE_INACTIVE', 409)
        raise DomainError('AGREEMENT_CREATION_CONDITIONS_CHANGED', 409)
    db.execute(insert(AgreementService), [dict(agreement_id=aid, service_id=s.id, service_name=s.name, category=s.category, scope=s.description, provider_responsibility=s.provider_responsibility, school_responsibility=s.school_responsibility, exclusions=s.exclusions) for s in services])
    audit(db, actor_id, school.id, 'AGREEMENT_CREATED', 'agreement', aid, package_id=package.id)
    return response(db, db.get(Agreement, aid))


def approve_agreement(db, actor_id, agreement_id):
    agreement = get_agreement(db, actor_id, agreement_id)
    school_id = agreement.school_id
    lock_school(db, actor_id, school_id, ADMIN)
    qualified = select(School.id).where(School.id == school_id, School.status == SchoolStatus.QUALIFIED).exists()
    has_services = select(AgreementService.id).where(AgreementService.agreement_id == agreement_id).exists()
    approved = update_if(db, Agreement, agreement_id, dict(status=AgreementStatus.APPROVED, approved_by=actor_id, approved_at=func.now()), Agreement.school_id == school_id, Agreement.status == AgreementStatus.DRAFT, scope(actor_id, school_id, ADMIN), qualified, has_services)
    if approved is None:
        def diagnose(item):
            if item.status == AgreementStatus.APPROVED:
                raise DomainError('AGREEMENT_ALREADY_APPROVED', 409)
            school = db.get(School, school_id)
            if school.status != SchoolStatus.QUALIFIED:
                raise DomainError(f'SCHOOL_NOT_QUALIFIED_{school.status.value}', 409)
            if not db.scalar(select(has_services)):
                raise DomainError('AGREEMENT_HAS_NO_SERVICES', 409)
        failed(db, actor_id, school_id, ADMIN, Agreement, agreement_id, 'AGREEMENT', diagnose)
    parent = select(Agreement.id).where(Agreement.id == agreement_id, Agreement.school_id == school_id, Agreement.status == AgreementStatus.APPROVED).exists()
    transitioned = update_if(db, School, school_id, dict(status=SchoolStatus.ONBOARDING, updated_at=func.now()), School.status == SchoolStatus.QUALIFIED, school_access(actor_id, ADMIN), parent)
    if transitioned is None:
        db.rollback()
        explain_actor(db, actor_id, ADMIN)
        school = get_school(db, actor_id, school_id)
        raise DomainError(f'SCHOOL_APPROVAL_TRANSITION_{school.status.value}', 409)
    current = db.get(Agreement, agreement_id, populate_existing=True)
    generate_milestones(db, current)
    audit(db, actor_id, school_id, 'AGREEMENT_APPROVED', 'agreement', agreement_id)
    audit(db, actor_id, school_id, 'SCHOOL_ONBOARDING_STARTED', 'school', school_id, agreement_id=agreement_id)
    return response(db, current)
