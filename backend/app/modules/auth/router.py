from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import create_access_token
from app.modules.auth.dependencies import get_current_user, require_admin
from app.modules.auth.models import User
from app.modules.auth.schemas import LoginRequest, TokenResponse, UserCreate, UserResponse
from app.modules.auth.service import (
    AccountUnavailable, AdminAuthorizationChanged, AdminRequired,
    EmailAlreadyExists, authenticate, create_user,
)

router = APIRouter(prefix='/auth', tags=['Authentication'])


@router.post('/login', response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    user = authenticate(db, data.email, data.password.get_secret_value())
    if user is None:
        raise HTTPException(401, 'INVALID_CREDENTIALS', headers={'WWW-Authenticate': 'Bearer'})
    return TokenResponse(access_token=create_access_token(user.id))


@router.get('/me', response_model=UserResponse)
def me(user: User = Depends(get_current_user)):
    return user


@router.post('/users', response_model=UserResponse, status_code=201)
def add_user(
    data: UserCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    try:
        return create_user(db, admin.id, data)
    except AccountUnavailable:
        raise HTTPException(401, 'ACCOUNT_UNAVAILABLE', headers={'WWW-Authenticate': 'Bearer'}) from None
    except AdminRequired:
        raise HTTPException(403, 'ADMIN_REQUIRED') from None
    except AdminAuthorizationChanged:
        raise HTTPException(409, 'ADMIN_AUTHORIZATION_CHANGED') from None
    except EmailAlreadyExists:
        raise HTTPException(409, 'EMAIL_ALREADY_EXISTS') from None
