from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import create_access_token
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.auth.schemas import LoginRequest, TokenResponse, UserResponse
from app.modules.auth.service import authenticate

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
