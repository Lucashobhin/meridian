from sqlalchemy import insert, literal, select, update, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.domain import DomainError, actor_allowed, explain_actor, lock_users, unique_violation
from app.core.operations import transaction
from app.modules.auth.models import Role
from app.modules.catalog.models import Package, PackageService, Service
from app.modules.catalog.service import package_response
from app.modules.catalog.schemas import ServiceResponse
from app.modules.audit.service import record_audit
from app.modules.package_offerings.models import PackageOffering
from app.modules.package_offerings.schemas import OfferingResponse, OfferingView, OfferingWrite

ADMIN = (Role.ADMIN,)
PROVIDERS = (Role.ADMIN, Role.MANAGER)


def get_view(db: Session, actor_id: int, package_id: int) -> OfferingView:
    explain_actor(db, actor_id, PROVIDERS)
    package = db.get(Package, package_id, populate_existing=True)
    if package is None:
        raise DomainError('PACKAGE_NOT_FOUND', 404)
    services = list(db.scalars(select(Service).join(PackageService, PackageService.service_id == Service.id)
                              .where(PackageService.package_id == package_id).order_by(Service.id)))
    offering = db.scalar(select(PackageOffering).where(PackageOffering.package_id == package_id).execution_options(populate_existing=True))
    return OfferingView(package=package_response(package, [s.id for s in services]),
                        services=[ServiceResponse.model_validate(s) for s in services],
                        offering=OfferingResponse.model_validate(offering) if offering else None)


def explain_conflict(db, actor_id, package_id):
    explain_actor(db, actor_id, ADMIN)
    if db.get(Package, package_id, populate_existing=True) is None:
        raise DomainError('PACKAGE_NOT_FOUND', 404)
    raise DomainError('OFFERING_VERSION_CONFLICT', 409)


def save(db: Session, actor_id: int, package_id: int, data: OfferingWrite) -> OfferingView:
    values = data.model_dump(exclude={'expected_version'})
    try:
        with transaction(db):
            lock_users(db, actor_id)
            # Serialize edits for the same package, including the first insert.
            package = db.scalar(select(Package.id).where(Package.id == package_id).with_for_update())
            if package is None:
                db.rollback()
                explain_conflict(db, actor_id, package_id)
            allowed = actor_allowed(actor_id, ADMIN)
            package_exists = select(Package.id).where(Package.id == package_id).exists()
            if data.expected_version == 0:
                absent = ~select(PackageOffering.id).where(PackageOffering.package_id == package_id).exists()
                payload = dict(package_id=package_id, **values, updated_by=actor_id, version=1)
                source = select(*(literal(v) for v in payload.values())).where(allowed, package_exists, absent)
                statement = insert(PackageOffering).from_select(list(payload), source).returning(PackageOffering.id)
            else:
                statement = update(PackageOffering).where(
                    PackageOffering.package_id == package_id,
                    PackageOffering.version == data.expected_version, allowed, package_exists,
                ).values(**values, updated_by=actor_id, updated_at=func.now(), version=data.expected_version + 1).returning(PackageOffering.id)
            offering_id = db.execute(statement).scalar_one_or_none()
            if offering_id is None:
                db.rollback()
                explain_conflict(db, actor_id, package_id)
            record_audit(db, actor_id=actor_id, action='PACKAGE_OFFERING_CREATED' if data.expected_version == 0 else 'PACKAGE_OFFERING_UPDATED',
                         entity_type='package_offering', entity_id=offering_id,
                         details={'package_id': package_id, 'version': data.expected_version + 1})
            # Build response before commit: no post-commit error from a later edit.
            result = get_view(db, actor_id, package_id)
        return result
    except IntegrityError as exc:
        db.rollback()
        if unique_violation(exc, 'package_offerings_package_id_key', 'UNIQUE constraint failed: package_offerings.package_id'):
            explain_conflict(db, actor_id, package_id)
        raise
