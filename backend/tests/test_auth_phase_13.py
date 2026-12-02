import os
from datetime import datetime, timedelta, timezone

os.environ['DATABASE_URL'] = 'sqlite://'
os.environ['JWT_SECRET'] = 'sandbox-only-secret-012345678901234567890123456789'

import jwt
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine, event, select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, settings
from app.core.database import Base, get_db
from app.core.security import create_access_token, hash_password, verify_password
from app.main import app
from app.modules.auth.models import Role, User
from app.modules.auth.schemas import AdminCreate
from app.modules.auth.service import EmailAlreadyExists, create_admin

PASSWORD = 'Test-only-password-123'
EMAIL = 'admin@example.com'


@pytest.fixture
def setup():
    engine = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, autoflush=False)
    def override():
        with sessions() as db:
            yield db
    app.dependency_overrides[get_db] = override
    with TestClient(app) as client:
        yield client, sessions
    app.dependency_overrides.clear()
    engine.dispose()


def admin(sessions, email=EMAIL):
    with sessions() as db:
        return create_admin(db, AdminCreate(full_name=' Test Admin ', email=email, password=PASSWORD))


def login(client, email=EMAIL, password=PASSWORD):
    return client.post('/auth/login', json={'email': email, 'password': password})


def me(client, token):
    return client.get('/auth/me', headers={'Authorization': f'Bearer {token}'})


def test_hashing():
    a, b = hash_password(PASSWORD), hash_password(PASSWORD)
    assert a != b and a != PASSWORD and a.startswith('$argon2id$')
    assert verify_password(PASSWORD, a)
    assert not verify_password('wrong', a)
    assert not verify_password(PASSWORD, 'broken hash')


def test_admin_creation(setup):
    _, sessions = setup
    user = admin(sessions, 'ADMIN@EXAMPLE.COM')
    assert user.role == Role.ADMIN and user.is_active
    assert user.email == EMAIL and user.full_name == 'Test Admin'
    assert verify_password(PASSWORD, user.hashed_password)


def test_duplicate_email_rollback(setup):
    _, sessions = setup
    admin(sessions)
    with sessions() as db:
        with pytest.raises(EmailAlreadyExists, match='EMAIL_ALREADY_EXISTS'):
            create_admin(db, AdminCreate(full_name='Another', email='ADMIN@example.com', password=PASSWORD))
        assert db.scalar(select(func.count()).select_from(User)) == 1
        assert db.scalar(select(User.full_name)) == 'Test Admin'


def test_failure_after_flush_rolls_back(setup):
    _, sessions = setup
    with sessions() as db:
        def fail(session, flush_context):
            raise RuntimeError('simulated failure after insert')
        event.listen(db, 'after_flush', fail, once=True)
        with pytest.raises(RuntimeError, match='simulated failure'):
            create_admin(db, AdminCreate(full_name='Test', email=EMAIL, password=PASSWORD))
        assert db.scalar(select(func.count()).select_from(User)) == 0
    with sessions() as db:
        assert db.scalar(select(func.count()).select_from(User)) == 0


def test_unrelated_integrity_error_not_mislabeled(setup):
    _, sessions = setup
    with sessions() as db:
        def fail(session, flush_context):
            raise IntegrityError('simulated unrelated failure', {}, Exception('other'))
        event.listen(db, 'after_flush', fail, once=True)
        with pytest.raises(IntegrityError):
            create_admin(db, AdminCreate(full_name='Test', email=EMAIL, password=PASSWORD))
        assert db.scalar(select(func.count()).select_from(User)) == 0


@pytest.mark.parametrize('data', [{'full_name':'  '}, {'email':'invalid'}, {'password':'short'}, {'password':'a'*129}])
def test_invalid_admin_input(data):
    fields = dict(full_name='Test', email=EMAIL, password=PASSWORD)
    fields.update(data)
    with pytest.raises(ValidationError):
        AdminCreate(**fields)


def test_login_and_me(setup):
    client, sessions = setup
    user = admin(sessions)
    response = login(client, 'ADMIN@EXAMPLE.COM')
    assert response.status_code == 200 and response.json()['token_type'] == 'bearer'
    token = response.json()['access_token']
    claims = jwt.decode(token, settings.jwt_secret, algorithms=['HS256'])
    assert claims['exp'] - claims['iat'] == 28800 and claims['sub'] == str(user.id)
    response = me(client, token)
    assert response.status_code == 200
    assert response.json() == dict(id=user.id, full_name='Test Admin', email=EMAIL, role='ADMIN', is_active=True)


@pytest.mark.parametrize('email,password', [(EMAIL,'wrong'), ('unknown@example.com',PASSWORD), (EMAIL,''), (EMAIL,'x'*129)])
def test_invalid_credentials(setup,email,password):
    client, sessions = setup
    admin(sessions)
    r = login(client,email,password)
    assert r.status_code == 401 and r.json()['detail'] == 'INVALID_CREDENTIALS'
    assert r.headers['www-authenticate'] == 'Bearer'


def test_missing_token(setup):
    client, _ = setup
    r = client.get('/auth/me')
    assert r.status_code == 401 and r.json()['detail'] == 'AUTHENTICATION_REQUIRED'


@pytest.mark.parametrize('kind', ['expired','wrong_signature','malformed','missing_claim','bad_subject','oversized_subject','bad_iat','wrong_algorithm'])
def test_invalid_tokens(setup,kind):
    client, sessions = setup
    user = admin(sessions)
    now = datetime.now(timezone.utc)
    claims = {'sub':str(user.id),'iat':now,'exp':now+timedelta(minutes=30)}
    secret = settings.jwt_secret
    alg = 'HS256'
    if kind == 'expired': claims.update(iat=now-timedelta(hours=1),exp=now-timedelta(seconds=1))
    if kind == 'wrong_signature': secret = 'different-secret-that-is-long-enough-for-testing'
    if kind == 'missing_claim': del claims['exp']
    if kind == 'bad_subject': claims['sub'] = 'abc'
    if kind == 'oversized_subject': claims['sub'] = '2147483648'
    if kind == 'bad_iat': claims['iat'] = []
    if kind == 'wrong_algorithm': alg = 'HS384'
    token = 'broken.token' if kind == 'malformed' else jwt.encode(claims,secret,algorithm=alg)
    r = me(client,token)
    assert r.status_code == 401 and r.json()['detail'] == 'INVALID_TOKEN'


def test_disabled_user(setup):
    client,sessions = setup
    user = admin(sessions)
    token = login(client).json()['access_token']
    with sessions() as db:
        db.get(User,user.id).is_active = False
        db.commit()
    assert login(client).json()['detail'] == 'INVALID_CREDENTIALS'
    r = me(client,token)
    assert r.status_code == 401 and r.json()['detail'] == 'ACCOUNT_UNAVAILABLE'


def test_missing_user(setup):
    client,_ = setup
    r = me(client,create_access_token(999))
    assert r.status_code == 401 and r.json()['detail'] == 'ACCOUNT_UNAVAILABLE'


def test_health(setup):
    client,_ = setup
    assert client.get('/health').json() == {'status':'ok','database':'connected'}


def test_short_secret():
    with pytest.raises(ValidationError):
        Settings(database_url='sqlite://',jwt_secret='short')


def test_no_public_registration(setup):
    client,_ = setup
    assert client.post('/auth/register',json={}).status_code == 404
