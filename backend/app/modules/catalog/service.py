from sqlalchemy import func, insert, literal, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.domain import DomainError, actor_allowed, explain_actor, lock_users, unique_violation
from app.modules.audit.service import record_audit
from app.modules.auth.models import Role
from app.modules.catalog.models import Package, PackageService, Service
from app.modules.catalog.schemas import PackageCreate, PackageResponse, ServiceCreate

ADMIN = (Role.ADMIN,)


def list_services(db: Session, offset: int, limit: int):
    return list(db.scalars(select(Service).order_by(Service.id).offset(offset).limit(limit)))


def create_service(db: Session, actor_id: int, data: ServiceCreate) -> Service:
    values = data.model_dump()
    try:
        lock_users(db, actor_id)
        source = select(*(literal(value) for value in values.values())).where(actor_allowed(actor_id, ADMIN))
        service_id = db.execute(insert(Service).from_select(list(values), source).returning(Service.id)).scalar_one_or_none()
        if service_id is None:
            db.rollback()
            explain_actor(db, actor_id, ADMIN)
            raise DomainError('AUTHORIZATION_CHANGED', 409)
        record_audit(db, actor_id=actor_id, action='SERVICE_CREATED', entity_type='service', entity_id=service_id)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if unique_violation(exc, 'services_name_key', 'UNIQUE constraint failed: services.name'):
            raise DomainError('SERVICE_NAME_ALREADY_EXISTS', 409) from None
        raise
    except Exception:
        db.rollback()
        raise
    return db.get(Service, service_id)


def package_response(package: Package, service_ids: list[int]) -> PackageResponse:
    return PackageResponse(id=package.id, name=package.name, description=package.description,
                           annual_fee=package.annual_fee, pricing_basis=package.pricing_basis,
                           support_limits=package.support_limits, exclusions=package.exclusions,
                           is_active=package.is_active, service_ids=service_ids)


def list_packages(db: Session, offset: int, limit: int):
    packages = list(db.scalars(select(Package).order_by(Package.id).offset(offset).limit(limit)))
    grouped = {package.id: [] for package in packages}
    for package_id, service_id in db.execute(select(PackageService.package_id, PackageService.service_id).where(PackageService.package_id.in_(grouped)).order_by(PackageService.service_id)):
        grouped[package_id].append(service_id)
    return [package_response(package, grouped[package.id]) for package in packages]


def create_package(db: Session, actor_id: int, data: PackageCreate) -> PackageResponse:
    ids = sorted(data.service_ids)
    values = data.model_dump(exclude={'service_ids'})
    try:
        lock_users(db, actor_id)
        db.execute(select(Service.id).where(Service.id.in_(ids)).order_by(Service.id).with_for_update()).all()
        active_count = select(func.count(Service.id)).where(Service.id.in_(ids), Service.is_active.is_(True)).scalar_subquery()
        source = select(*(literal(value) for value in values.values())).where(actor_allowed(actor_id, ADMIN), active_count == len(ids))
        package_id = db.execute(insert(Package).from_select(list(values), source).returning(Package.id)).scalar_one_or_none()
        if package_id is None:
            db.rollback()
            explain_actor(db, actor_id, ADMIN)
            states = dict(db.execute(select(Service.id, Service.is_active).where(Service.id.in_(ids))).all())
            if any(service_id not in states for service_id in ids):
                raise DomainError('SERVICE_NOT_FOUND', 404)
            if any(not states[service_id] for service_id in ids):
                raise DomainError('SERVICE_INACTIVE', 409)
            raise DomainError('PACKAGE_SERVICE_STATE_CHANGED', 409)
        db.execute(insert(PackageService), [{'package_id': package_id, 'service_id': service_id} for service_id in ids])
        record_audit(db, actor_id=actor_id, action='PACKAGE_CREATED', entity_type='package', entity_id=package_id, details={'service_ids': ids})
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if unique_violation(exc, 'packages_name_key', 'UNIQUE constraint failed: packages.name'):
            raise DomainError('PACKAGE_NAME_ALREADY_EXISTS', 409) from None
        raise
    except Exception:
        db.rollback()
        raise
    return package_response(db.get(Package, package_id), ids)
