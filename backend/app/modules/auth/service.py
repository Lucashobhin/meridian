from sqlalchemy import insert, literal, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.modules.auth.models import Role, User
from app.modules.auth.schemas import AdminCreate, UserCreate


class EmailAlreadyExists(Exception):
    pass


# Used to keep nonexistent-user login work comparable to existing-user login.
DUMMY_HASH = hash_password('not-a-real-user-password')


def create_admin(db: Session, data: AdminCreate) -> User:
    email = data.email.lower()
    user = User(
        full_name=data.full_name,
        email=email,
        hashed_password=hash_password(data.password.get_secret_value()),
        role=Role.ADMIN,
    )
    try:
        db.add(user)
        db.commit()
    except IntegrityError:
        db.rollback()
        if db.scalar(select(User.id).where(User.email == email)) is not None:
            raise EmailAlreadyExists('EMAIL_ALREADY_EXISTS') from None
        raise
    except Exception:
        db.rollback()
        raise
    db.refresh(user)
    return user


def authenticate(db: Session, email: str, password: str) -> User | None:
    if not 1 <= len(password) <= 128:
        return None
    user = db.scalar(select(User).where(User.email == email.lower()))
    valid = verify_password(password, user.hashed_password if user else DUMMY_HASH)
    if not user or not valid or not user.is_active:
        return None
    return user


class AccountUnavailable(Exception):
    pass


class AdminRequired(Exception):
    pass


class AdminAuthorizationChanged(Exception):
    pass


def create_user(db: Session, actor_id: int, data: UserCreate) -> User:
    email = data.email.lower()
    password_hash = hash_password(data.password.get_secret_value())
    source = select(
        literal(data.full_name), literal(email),
        literal(password_hash), literal(data.role.value),
    ).select_from(User).where(
        User.id == actor_id,
        User.is_active.is_(True),
        User.role == Role.ADMIN,
    ).with_for_update()
    statement = insert(User).from_select(
        ['full_name', 'email', 'hashed_password', 'role'], source,
    ).returning(User.id)

    try:
        user_id = db.execute(statement).scalar_one_or_none()
        if user_id is None:
            db.rollback()
            actor = db.get(User, actor_id)
            if actor is None or not actor.is_active:
                raise AccountUnavailable('ACCOUNT_UNAVAILABLE')
            if actor.role != Role.ADMIN:
                raise AdminRequired('ADMIN_REQUIRED')
            raise AdminAuthorizationChanged('ADMIN_AUTHORIZATION_CHANGED')
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        # Classify only the actual email uniqueness violation.
        original = exc.orig
        constraint = getattr(getattr(original, 'diag', None), 'constraint_name', None)
        email_conflict = (
            getattr(original, 'sqlstate', None) == '23505'
            and constraint == 'users_email_key'
        ) or str(original) == 'UNIQUE constraint failed: users.email'
        if email_conflict:
            raise EmailAlreadyExists('EMAIL_ALREADY_EXISTS') from None
        raise
    except Exception:
        db.rollback()
        raise
    return db.get(User, user_id)
