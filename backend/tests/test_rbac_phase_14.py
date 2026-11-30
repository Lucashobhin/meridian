import os
os.environ['DATABASE_URL'] = 'sqlite://'
os.environ['JWT_SECRET'] = 'sandbox-only-secret-012345678901234567890123456789'

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select, func, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.core.database import Base, get_db
from app.core.security import create_access_token, verify_password
from app.main import app
from app.modules.auth.models import Role, User
from app.modules.auth.schemas import AdminCreate, UserCreate
from app.modules.auth.service import (
    AccountUnavailable, AdminAuthorizationChanged, AdminRequired, EmailAlreadyExists, create_admin, create_user,
)

PASSWORD = 'Test-only-password-123'
EMAIL = 'admin@example.com'

@pytest.fixture
def setup():
    engine = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, autoflush=False)
    with sessions() as db:
        actor_id = create_admin(db, AdminCreate(full_name='Admin', email=EMAIL, password=PASSWORD)).id
    def override():
        with sessions() as db:
            yield db
    app.dependency_overrides[get_db] = override
    with TestClient(app) as client:
        yield client, sessions, actor_id
    app.dependency_overrides.clear()
    engine.dispose()


def payload(**changes):
    return dict(full_name=' New User ', email='NEW@example.com', password=PASSWORD, role='MANAGER') | changes


def post(client, actor_id, **changes):
    headers = {'Authorization': f'Bearer {create_access_token(actor_id)}'} if actor_id is not None else {}
    return client.post('/auth/users', json=payload(**changes), headers=headers)


def count(sessions):
    with sessions() as db:
        return db.scalar(select(func.count()).select_from(User))


@pytest.mark.parametrize('role', list(Role))
def test_create_roles(setup, role):
    client, sessions, actor_id = setup
    r = post(client, actor_id, role=role.value)
    assert r.status_code == 201, r.text
    assert r.json() == dict(id=2, full_name='New User', email='new@example.com', role=role.value, is_active=True)
    with sessions() as db:
        assert verify_password(PASSWORD, db.get(User, 2).hashed_password)
    login = client.post('/auth/login', json={'email':'new@example.com','password':PASSWORD})
    assert login.status_code == 200
    assert client.get('/auth/me', headers={'Authorization':f"Bearer {login.json()['access_token']}"}).json()['role'] == role.value


@pytest.mark.parametrize('role', [Role.MANAGER, Role.SCHOOL_ADMIN])
def test_nonadmin_denied(setup, role):
    client, sessions, actor_id = setup
    new_id = post(client, actor_id, role=role.value).json()['id']
    r = post(client, new_id, email='other@example.com', role='ADMIN')
    assert (r.status_code, r.json()['detail']) == (403, 'ADMIN_REQUIRED')
    assert count(sessions) == 2


def test_no_token(setup):
    client, sessions, _ = setup
    r = post(client, None)
    assert (r.status_code, r.json()['detail']) == (401, 'AUTHENTICATION_REQUIRED')
    assert count(sessions) == 1


def test_bad_token(setup):
    client, sessions, _ = setup
    r = client.post('/auth/users', json=payload(), headers={'Authorization':'Bearer broken'})
    assert (r.status_code, r.json()['detail']) == (401, 'INVALID_TOKEN')
    assert count(sessions) == 1


@pytest.mark.parametrize('change,code,error', [({'role':Role.MANAGER},403,'ADMIN_REQUIRED'), ({'is_active':False},401,'ACCOUNT_UNAVAILABLE')])
def test_existing_token_after_change(setup, change, code, error):
    client, sessions, actor_id = setup
    token = create_access_token(actor_id)
    with sessions() as db:
        db.execute(update(User).where(User.id==actor_id).values(**change))
        db.commit()
    r = client.post('/auth/users',json=payload(),headers={'Authorization':f'Bearer {token}'})
    assert (r.status_code,r.json()['detail']) == (code,error)
    assert count(sessions) == 1


@pytest.mark.parametrize('change,error', [({'role':Role.MANAGER},AdminRequired), ({'is_active':False},AccountUnavailable)])
def test_conditional_insert_stale_identity(setup, change, error):
    _, sessions, actor_id = setup
    with sessions() as db:
        db.expire_on_commit = False
        actor = db.get(User, actor_id)
        assert actor.role == Role.ADMIN and actor.is_active
        db.execute(update(User).where(User.id==actor_id).values(**change).execution_options(synchronize_session=False))
        db.commit()
        assert actor.role == Role.ADMIN and actor.is_active  # stale ORM instance
        with pytest.raises(error):
            create_user(db,actor_id,UserCreate(**payload()))
    assert count(sessions) == 1


def test_missing_actor(setup):
    _, sessions, _ = setup
    with sessions() as db:
        with pytest.raises(AccountUnavailable, match='ACCOUNT_UNAVAILABLE'):
            create_user(db,999,UserCreate(**payload()))
    assert count(sessions) == 1


def test_duplicate_and_recovery(setup):
    client,sessions,actor_id=setup
    r = post(client,actor_id,email='ADMIN@EXAMPLE.COM')
    assert (r.status_code,r.json()['detail']) == (409,'EMAIL_ALREADY_EXISTS')
    assert count(sessions)==1
    with sessions() as db:
        with pytest.raises(EmailAlreadyExists):
            create_user(db,actor_id,UserCreate(**payload(email=EMAIL)))
        assert db.scalar(select(func.count()).select_from(User)) == 1
        create_user(db,actor_id,UserCreate(**payload()))
    assert count(sessions)==2


@pytest.mark.parametrize('change',[{'role':'OWNER'},{'role':None},{'email':'invalid'},{'password':'short'},{'full_name':'  '}])
def test_invalid_inputs(setup,change):
    client,sessions,actor_id=setup
    assert post(client,actor_id,**change).status_code==422
    assert count(sessions)==1


def test_missing_role(setup):
    client,sessions,actor_id=setup
    data=payload(); del data['role']
    r=client.post('/auth/users',json=data,headers={'Authorization':f'Bearer {create_access_token(actor_id)}'})
    assert r.status_code==422 and count(sessions)==1


def test_rollback_after_insert(setup):
    _,sessions,actor_id=setup
    with sessions() as db:
        def fail(session):
            assert session.scalar(select(func.count()).select_from(User))==2
            raise RuntimeError('simulated commit failure')
        event.listen(db,'before_commit',fail,once=True)
        with pytest.raises(RuntimeError,match='simulated commit failure'):
            create_user(db,actor_id,UserCreate(**payload()))
        assert db.scalar(select(func.count()).select_from(User))==1
    assert count(sessions)==1


def test_unrelated_integrity_error(setup):
    _,sessions,actor_id=setup
    with sessions() as db:
        def fail(session):
            raise IntegrityError('simulated',{},Exception('unrelated constraint'))
        event.listen(db,'before_commit',fail,once=True)
        with pytest.raises(IntegrityError):
            create_user(db,actor_id,UserCreate(**payload()))
    assert count(sessions)==1



def test_zero_rows_then_restored_authorization(setup, monkeypatch):
    _, sessions, actor_id = setup
    with sessions() as db:
        actor = db.get(User, actor_id)
        db.expire_on_commit = False
        db.execute(update(User).where(User.id == actor_id).values(is_active=False).execution_options(synchronize_session=False))
        db.commit()
        # Simulate authorization being restored between rollback and re-read.
        class RestoredActor:
            is_active = True
            role = Role.ADMIN
        monkeypatch.setattr(db, 'get', lambda *args: RestoredActor())
        with pytest.raises(AdminAuthorizationChanged, match='ADMIN_AUTHORIZATION_CHANGED'):
            create_user(db, actor_id, UserCreate(**payload()))
    assert count(sessions) == 1
