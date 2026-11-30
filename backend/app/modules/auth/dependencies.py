import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.modules.auth.models import Role, User

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(401, 'AUTHENTICATION_REQUIRED', headers={'WWW-Authenticate': 'Bearer'})
    try:
        user_id = decode_access_token(credentials.credentials)
    except jwt.InvalidTokenError:
        raise HTTPException(401, 'INVALID_TOKEN', headers={'WWW-Authenticate': 'Bearer'}) from None
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(401, 'ACCOUNT_UNAVAILABLE', headers={'WWW-Authenticate': 'Bearer'})
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != Role.ADMIN:
        raise HTTPException(403, 'ADMIN_REQUIRED')
    return user
