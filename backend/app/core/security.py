from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError

from app.core.config import settings

hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return hasher.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        return hasher.verify(hashed_password, password)
    except (VerificationError, InvalidHashError):
        return False


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {'sub': str(user_id), 'iat': now, 'exp': now + timedelta(minutes=30)},
        settings.jwt_secret,
        algorithm='HS256',
    )


def decode_access_token(token: str) -> int:
    try:
        payload = jwt.decode(
            token, settings.jwt_secret, algorithms=['HS256'],
            options={'require': ['sub', 'iat', 'exp']},
        )
    except (TypeError, ValueError, OverflowError):
        raise jwt.InvalidTokenError('Invalid claims') from None
    subject = payload['sub']
    if not isinstance(subject, str) or not subject.isascii() or not subject.isdecimal() or len(subject) > 10:
        raise jwt.InvalidTokenError('Invalid subject')
    user_id = int(subject)
    if not 1 <= user_id <= 2147483647:
        raise jwt.InvalidTokenError('Invalid subject')
    return user_id
