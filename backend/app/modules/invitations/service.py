import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from app.core.domain import DomainError, explain_actor
from app.core.operations import transaction, lock_school, scope, insert_if, update_if, audit
from app.core.security import hash_password
from app.modules.auth.models import Role, User
from app.modules.schools.models import School, SchoolMembership, SchoolStatus
from app.modules.schools.service import PROVIDER_ROLES, get_school
from app.modules.invitations.models import SchoolInvitation as Invitation


ALLOWED = (SchoolStatus.ONBOARDING, SchoolStatus.ACTIVE)


def digest(token):
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def eligible(school_id):
    return select(School.id).where(School.id == school_id, School.status.in_(ALLOWED)).exists()


def email_free(email):
    return ~select(User.id).where(func.lower(User.email) == email).exists()


def unavailable():
    return DomainError('INVITATION_INVALID_OR_UNAVAILABLE', 409)


def list_invitations(db, actor, school_id):
    explain_actor(db, actor, PROVIDER_ROLES)
    get_school(db, actor, school_id)
    return list(db.scalars(select(Invitation).where(Invitation.school_id == school_id, scope(actor, school_id)).order_by(Invitation.id.desc())))


def issue(db, actor, school_id, data):
    email = str(data.email).lower()
    token = secrets.token_urlsafe(32)
    try:
        with transaction(db):
            school = lock_school(db, actor, school_id)
            if school.status not in ALLOWED:
                raise DomainError('SCHOOL_PORTAL_NOT_READY', 409)
            if not db.scalar(select(email_free(email))):
                raise DomainError('EMAIL_ALREADY_EXISTS', 409)
            if db.scalar(select(Invitation.id).where(Invitation.pending_email == email)) is not None:
                raise DomainError('PENDING_INVITATION_EXISTS', 409)
            iid = insert_if(db, Invitation, dict(school_id=school_id, full_name=data.full_name, email=email, pending_email=email, token_hash=digest(token), created_by=actor, expires_at=datetime.now(timezone.utc)+timedelta(hours=48)), scope(actor, school_id), eligible(school_id), email_free(email), ~select(Invitation.id).where(Invitation.pending_email == email).exists())
            if iid is None:
                raise DomainError('INVITATION_CONDITIONS_CHANGED', 409)
            audit(db, actor, school_id, 'SCHOOL_INVITATION_CREATED', 'school_invitation', iid)
    except IntegrityError as exc:
        db.rollback()
        if db.scalar(select(Invitation.id).where(Invitation.pending_email == email)) is not None:
            raise DomainError('PENDING_INVITATION_EXISTS', 409) from None
        raise exc
    return db.get(Invitation, iid), token


def revoke(db, actor, school_id, iid):
    with transaction(db):
        lock_school(db, actor, school_id)
        item = db.scalar(select(Invitation).where(Invitation.id == iid, Invitation.school_id == school_id))
        if item is None:
            raise DomainError('INVITATION_NOT_FOUND', 404)
        if update_if(db, Invitation, iid, dict(status='REVOKED', pending_email=None, closed_at=func.now()), Invitation.school_id == school_id, Invitation.status == 'PENDING', scope(actor, school_id)) is None:
            raise DomainError('INVITATION_NOT_PENDING', 409)
        audit(db, actor, school_id, 'SCHOOL_INVITATION_REVOKED', 'school_invitation', iid)
    return db.get(Invitation, iid)


def accept(db, data):
    token_hash = digest(data.token.get_secret_value())
    # Check a high-entropy secret before spending Argon2 resources.
    item = db.scalar(select(Invitation).where(Invitation.token_hash == token_hash, Invitation.status == 'PENDING', Invitation.expires_at > func.now()))
    if item is None:
        raise unavailable()
    iid, school_id, issuer, email, name = item.id, item.school_id, item.created_by, item.email, item.full_name
    # Release the preliminary read transaction before hashing; recheck under locks.
    db.rollback()
    password_hash = hash_password(data.password.get_secret_value())
    try:
        with transaction(db):
            try:
                school = lock_school(db, issuer, school_id)
            except DomainError:
                raise unavailable() from None
            if school.status not in ALLOWED or not db.scalar(select(email_free(email))):
                raise unavailable()
            valid = select(Invitation.id).where(Invitation.id == iid, Invitation.token_hash == token_hash, Invitation.school_id == school_id, Invitation.status == 'PENDING', Invitation.expires_at > datetime.now(timezone.utc)).exists()
            uid = insert_if(db, User, dict(full_name=name, email=email, hashed_password=password_hash, role=Role.SCHOOL_ADMIN), valid, scope(issuer, school_id), eligible(school_id), email_free(email))
            if uid is None:
                raise unavailable()
            if update_if(db, Invitation, iid, dict(status='ACCEPTED', pending_email=None, accepted_user_id=uid, closed_at=func.now()), Invitation.status == 'PENDING', Invitation.token_hash == token_hash, Invitation.expires_at > datetime.now(timezone.utc), scope(issuer, school_id), eligible(school_id)) is None:
                raise unavailable()
            mid = insert_if(db, SchoolMembership, dict(user_id=uid, school_id=school_id), scope(issuer, school_id), eligible(school_id))
            if mid is None:
                raise unavailable()
            audit(db, uid, school_id, 'SCHOOL_INVITATION_ACCEPTED', 'school_invitation', iid)
            audit(db, uid, school_id, 'MEMBERSHIP_ASSIGNED', 'school_membership', mid, user_id=uid, invitation_id=iid)
    except IntegrityError as exc:
        db.rollback()
        if not db.scalar(select(email_free(email))):
            raise unavailable() from None
        raise exc
    return {'accepted': True}
