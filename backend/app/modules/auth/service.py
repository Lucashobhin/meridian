from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.modules.auth.models import Role, User
from app.modules.auth.schemas import AdminCreate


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
