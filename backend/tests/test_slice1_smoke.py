"""Two smoke groups; actual Alembic migrations on disposable SQLite."""
import os
from pathlib import Path

os.environ['DATABASE_URL'] = 'sqlite://'
os.environ['JWT_SECRET'] = 'sandbox-only-secret-012345678901234567890123456789'

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, func, inspect, select, update
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core import database
from app.core.security import create_access_token
from app.main import app
from app.modules.audit.models import AuditLog
from app.modules.auth.models import Role, User
from app.modules.catalog.models import Package, PackageService, Service
from app.modules.schools.models import School, SchoolMembership


@pytest.fixture
def setup(monkeypatch):
    engine = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
    @event.listens_for(engine, 'connect')
    def enable_fk(connection, _):
        connection.execute('PRAGMA foreign_keys=ON')
    monkeypatch.setattr(database, 'engine', engine)
    cfg = Config(str(Path(__file__).resolve().parents[1] / 'alembic.ini'))
    command.upgrade(cfg, '0002_schools_catalog')
    command.check(cfg)
    assert set(inspect(engine).get_table_names()) == {'alembic_version', 'users', 'schools', 'school_memberships', 'services', 'packages', 'package_services', 'audit_logs'}
    sessions = sessionmaker(bind=engine, autoflush=False)
    with sessions.begin() as db:
        db.add_all([User(full_name=role.value, email=f'{i}@example.com', hashed_password='unused-in-this-test', role=role)
                    for i, role in enumerate([Role.ADMIN, Role.MANAGER, Role.SCHOOL_ADMIN, Role.MANAGER], 1)])
    def override():
        with sessions() as db:
            yield db
    app.dependency_overrides[database.get_db] = override
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            yield client, sessions
    finally:
        app.dependency_overrides.pop(database.get_db, None)
        engine.dispose()


def headers(user_id):
    return {'Authorization': f'Bearer {create_access_token(user_id)}'}


def school(name):
    return dict(name=name, city='Bengaluru', state='Karnataka', contact_name='Demo Contact', contact_email='contact@example.com', stage='ESTABLISHMENT')


def test_school_workflow_and_scope(setup):
    client, sessions = setup
    def post(path, user, body=None):
        return client.post(path, headers=headers(user), json=body)
    def get(path, user):
        return client.get(path, headers=headers(user))
    a = post('/schools', 1, school('Greenfield')).json()
    b_response = post('/schools', 2, school('Horizon'))
    assert b_response.status_code == 201, b_response.text
    b = b_response.json()
    assert a['status'] == 'PROSPECT' and a['id'] != b['id']
    assert post('/schools', 3, school('Denied')).json()['detail'] == 'ROLE_NOT_ALLOWED'
    assert len(get('/schools', 1).json()) == 2
    assert [s['id'] for s in get('/schools', 2).json()] == [b['id']]
    assert get(f"/schools/{a['id']}", 2).status_code == 404
    assert get('/schools', 3).json() == []
    assert len(get('/schools/assignees', 1).json()) == 3
    assert get('/schools/assignees', 2).status_code == 403
    path = f"/schools/{a['id']}/memberships"
    assert post(path, 1, {'user_id': 2}).status_code == 201
    assert post(path, 1, {'user_id': 3}).status_code == 201
    assert len(get(path, 1).json()) == 2
    assert post(path, 2, {'user_id': 4}).status_code == 403
    assert post(path, 1, {'user_id': 3}).json()['detail'] == 'MEMBERSHIP_ALREADY_EXISTS'
    assert post(f"/schools/{b['id']}/memberships", 1, {'user_id': 3}).json()['detail'] == 'SCHOOL_ADMIN_ALREADY_ASSIGNED'
    assert post(path, 1, {'user_id': 999}).json()['detail'] == 'ASSIGNEE_NOT_FOUND'
    assert post(path, 1, {'user_id': 1}).json()['detail'] == 'INVALID_ASSIGNEE_ROLE'
    assert [s['id'] for s in get('/schools?search=green', 3).json()] == [a['id']]
    assert get(f"/schools/{b['id']}", 3).status_code == 404
    q = f"/schools/{a['id']}/qualify"
    assert post(q, 3).status_code == 403
    assert post(q, 4).status_code == 404
    assert post(q, 2).json()['status'] == 'QUALIFIED'
    assert post(q, 1).json()['detail'] == 'SCHOOL_ALREADY_QUALIFIED'
    with sessions() as db:
        assert db.scalar(select(func.count()).select_from(School)) == 2
        assert db.scalar(select(func.count()).select_from(SchoolMembership)) == 3
        assert db.scalar(select(func.count()).select_from(AuditLog)) == 6


def test_catalog_and_atomic_rollback(setup):
    client, sessions = setup
    def post(path, user, body):
        return client.post(path, headers=headers(user), json=body)
    service = dict(name='Compliance coordination', description='Track agreed deadlines', category='Compliance', provider_responsibility='Coordinate and review', school_responsibility='Submit records')
    assert post('/catalog/services', 2, service).status_code == 403
    r = post('/catalog/services', 1, service)
    assert r.status_code == 201, r.text
    sid = r.json()['id']
    assert post('/catalog/services', 1, service).json()['detail'] == 'SERVICE_NAME_ALREADY_EXISTS'
    p = dict(name='Strategic', description='Annual support', annual_fee='1000000.00', service_ids=[sid])
    assert post('/catalog/packages', 1, p | {'service_ids': [999]}).json()['detail'] == 'SERVICE_NOT_FOUND'
    assert post('/catalog/packages', 1, p | {'service_ids': [sid, sid]}).status_code == 422
    assert post('/catalog/packages', 1, p | {'annual_fee': '-1'}).status_code == 422
    with sessions.begin() as db:
        db.execute(update(Service).where(Service.id == sid).values(is_active=False))
    assert post('/catalog/packages', 1, p).json()['detail'] == 'SERVICE_INACTIVE'
    with sessions.begin() as db:
        db.execute(update(Service).where(Service.id == sid).values(is_active=True))
    # Real business inserts execute before the deliberately failed audit flush.
    def fail_audit(mapper, connection, target):
        raise RuntimeError('simulated audit failure')
    event.listen(AuditLog, 'before_insert', fail_audit)
    try:
        assert post('/catalog/packages', 1, p).status_code == 500
        assert post('/schools', 2, school('Rollback')).status_code == 500
    finally:
        event.remove(AuditLog, 'before_insert', fail_audit)
    with sessions() as db:
        for model in (Package, PackageService, School, SchoolMembership):
            assert db.scalar(select(func.count()).select_from(model)) == 0
        assert db.scalar(select(func.count()).select_from(AuditLog)) == 1
    r = post('/catalog/packages', 1, p)
    assert r.status_code == 201, r.text
    assert r.json()['annual_fee'] == '1000000.00' and r.json()['service_ids'] == [sid]
    assert post('/catalog/packages', 1, p).json()['detail'] == 'PACKAGE_NAME_ALREADY_EXISTS'
    assert client.get('/catalog/packages', headers=headers(3)).json()[0]['service_ids'] == [sid]
    with sessions() as db:
        assert db.scalar(select(func.count()).select_from(Package)) == 1
        assert db.scalar(select(func.count()).select_from(PackageService)) == 1
        assert db.scalar(select(func.count()).select_from(AuditLog)) == 2
