"""Two end-to-end smoke groups against a real Alembic-migrated in-memory DB."""
import os
from datetime import date, timedelta
from pathlib import Path

os.environ['DATABASE_URL'] = 'sqlite://'
os.environ['JWT_SECRET'] = 'sandbox-only-secret-012345678901234567890123456789'

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, func, select, update, inspect
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.core import database
from app.core.security import create_access_token
from app.core.idempotency import IdempotencyKey
from app.main import app
from app.modules.audit.models import AuditLog
from app.modules.auth.models import Role, User
from app.modules.catalog.models import Package, Service
from app.modules.agreements.models import Agreement, AgreementService
from app.modules.onboarding.models import Milestone
from app.modules.schools.models import School
from app.modules.compliance.models import ComplianceTask, Evidence


@pytest.fixture
def workspace(monkeypatch):
    engine = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
    @event.listens_for(engine, 'connect')
    def foreign_keys(connection, _):
        connection.execute('PRAGMA foreign_keys=ON')
    monkeypatch.setattr(database, 'engine', engine)
    cfg = Config(str(Path(__file__).resolve().parents[1] / 'alembic.ini'))
    command.upgrade(cfg, '0003_operations')
    command.check(cfg)
    assert set(inspect(engine).get_table_names()) == set(database.Base.metadata.tables) | {'alembic_version'}
    sessions = sessionmaker(bind=engine, autoflush=False)
    with sessions.begin() as db:
        db.add_all([User(full_name=role.value, email=f'test{i}@example.com', hashed_password='unused', role=role) for i, role in enumerate((Role.ADMIN, Role.MANAGER, Role.SCHOOL_ADMIN, Role.MANAGER), 1)])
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


def h(user, key=None):
    headers = {'Authorization': f'Bearer {create_access_token(user)}'}
    if key:
        headers['Idempotency-Key'] = key
    return headers


def request(client, method, url, user=1, body=None, expected=200, key=None):
    r = client.request(method, url, headers=h(user, key), json=body)
    assert r.status_code == expected, (method, url, r.status_code, r.text[:1000])
    return r.json()


def prepare(client):
    school = dict(name='Greenfield Demo', city='Bengaluru', state='Karnataka', contact_name='Demo', contact_email='demo@example.com', stage='ESTABLISHMENT')
    sid = request(client, 'POST', '/schools', body=school, expected=201, key='school-one')['id']
    assert request(client, 'POST', '/schools', body=school, expected=201, key='school-one')['id'] == sid
    assert request(client, 'POST', '/schools', body=school | {'name': 'Changed'}, expected=409, key='school-one')['detail'] == 'IDEMPOTENCY_KEY_REUSED'
    for uid in (2, 3):
        request(client, 'POST', f'/schools/{sid}/memberships', body={'user_id': uid}, expected=201)
    request(client, 'POST', f'/schools/{sid}/qualify')
    other = request(client, 'POST', '/schools', 4, school | {'name': 'Other school'}, expected=201)['id']
    service = request(client, 'POST', '/catalog/services', body=dict(name='Compliance coordination', description='Track agreed obligations', category='Compliance', provider_responsibility='Coordinate reviews', school_responsibility='Supply documents', exclusions='No approval guarantee'), expected=201)
    pkg = request(client, 'POST', '/catalog/packages', body=dict(name='Strategic', description='Annual support', annual_fee='1000000', service_ids=[service['id']], support_limits='Monthly reviews', exclusions='Legal advice excluded'), expected=201)
    today = date.today()
    data = dict(school_id=sid, package_id=pkg['id'], start_date=str(today-timedelta(days=20)), end_date=str(today+timedelta(days=40)), renewal_date=str(today+timedelta(days=10)))
    return sid, other, service, pkg, data


def test_agreement_idempotency_snapshot_atomicity(workspace):
    client, sessions = workspace
    sid, other, svc, pkg, data = prepare(client)
    assert request(client, 'POST', '/agreements', 4, data, expected=404)['detail'] == 'SCHOOL_NOT_FOUND'
    assert request(client, 'POST', '/agreements', 3, data, expected=403)['detail'] == 'ROLE_NOT_ALLOWED'
    a = request(client, 'POST', '/agreements', 2, data, expected=201, key='agreement-one')
    assert request(client, 'POST', '/agreements', 2, data, expected=201, key='agreement-one') == a
    assert request(client, 'POST', '/agreements', 2, data | {'annual_fee': '1'}, expected=409, key='agreement-one')['detail'] == 'IDEMPOTENCY_KEY_REUSED'
    aid = a['id']
    with sessions.begin() as db:
        db.execute(update(Service).where(Service.id == svc['id']).values(description='CHANGED', provider_responsibility='CHANGED'))
        db.execute(update(Package).where(Package.id == pkg['id']).values(annual_fee=1, support_limits='CHANGED'))
    assert request(client, 'GET', f'/agreements/{aid}', 3)['services'][0]['provider_responsibility'] == 'Coordinate reviews'
    assert request(client, 'POST', f'/agreements/{aid}/approve', 2, expected=403)['detail'] == 'ADMIN_REQUIRED'
    def fail_audit(mapper, connection, target):
        raise RuntimeError('simulated audit failure')
    event.listen(AuditLog, 'before_insert', fail_audit)
    try:
        assert client.post(f'/agreements/{aid}/approve', headers=h(1,'approve-one')).status_code == 500
        assert client.post('/schools', headers=h(1,'rollback-school'), json=dict(name='Rollback', city='X', state='X', contact_name='X', contact_email='x@example.com', stage='OPERATIONAL')).status_code == 500
    finally:
        event.remove(AuditLog, 'before_insert', fail_audit)
    with sessions() as db:
        assert db.get(Agreement, aid).status.value == 'DRAFT'
        assert db.get(School, sid).status.value == 'QUALIFIED'
        assert db.scalar(select(func.count()).select_from(Milestone)) == 0
        assert db.scalar(select(func.count()).select_from(IdempotencyKey)) == 2
        assert db.scalar(select(func.count()).select_from(School)) == 2
    approved = request(client, 'POST', f'/agreements/{aid}/approve', key='approve-one')
    assert approved['status'] == 'APPROVED' and approved['annual_fee'] == '1000000.00' and approved['support_limits'] == 'Monthly reviews'
    assert request(client, 'POST', f'/agreements/{aid}/approve', key='approve-one') == approved
    assert request(client, 'POST', f'/agreements/{aid}/approve', expected=409)['detail'] == 'AGREEMENT_ALREADY_APPROVED'
    assert request(client, 'GET', f'/schools/{sid}')['status'] == 'ONBOARDING'
    milestones = request(client, 'GET', f'/milestones?school_id={sid}', 3)
    assert len(milestones) == 4 and request(client, 'GET', '/milestones', 4) == []
    for m in milestones:
        request(client, 'POST', f"/milestones/{m['id']}/complete", 2, {'completion_note': 'Verified demo activity'})
    assert request(client, 'GET', f'/schools/{sid}')['status'] == 'ACTIVE'
    assert request(client, 'POST', f"/milestones/{milestones[0]['id']}/complete", 2, {'completion_note': 'Again'}, expected=409)['detail'] == 'MILESTONE_ALREADY_COMPLETED'
    summary = request(client, 'GET', '/dashboard/summary', 3)
    assert summary['total_schools'] == 1 and summary['active_agreements'] == 1 and summary['annual_contract_value'] == '1000000.00' and summary['upcoming_renewals'] == 1
    assert request(client, 'GET', '/dashboard/summary', 4)['active_agreements'] == 0


def test_service_delivery_and_engagement(workspace):
    client, sessions = workspace
    sid, other, svc, pkg, data = prepare(client)
    a = request(client, 'POST', '/agreements', body=data, expected=201)
    request(client, 'POST', f"/agreements/{a['id']}/approve")
    task_data = dict(agreement_service_id=a['services'][0]['id'], title='Review documentation', description='Collect agreed records', assigned_to=3, due_date=str(date.today()-timedelta(days=1)), requires_evidence=True)
    assert request(client, 'POST', '/compliance/tasks', 2, task_data | {'assigned_to':4}, expected=409)['detail'] == 'ASSIGNEE_NOT_ALLOWED'
    task = request(client, 'POST', '/compliance/tasks', 2, task_data, expected=201)
    tid = task['id']
    assert task['is_overdue'] is True
    assert request(client, 'PATCH', f'/compliance/tasks/{tid}', 2, {'status':'COMPLETED'}, expected=409)['detail'] == 'APPROVED_EVIDENCE_REQUIRED'
    evidence_data = dict(original_filename='demo.txt', content_type='text/plain', content_base64='ZGVtbyBmaWxl')
    ev = request(client, 'POST', f'/compliance/tasks/{tid}/evidence', 3, evidence_data, expected=201)
    eid = ev['id']
    assert client.get(f'/evidence/{eid}/download', headers=h(3)).content == b'demo file'
    assert client.get(f'/evidence/{eid}/download', headers=h(4)).status_code == 404
    assert request(client, 'POST', f'/evidence/{eid}/review', 3, {'status':'APPROVED'}, expected=403)['detail'] == 'ROLE_NOT_ALLOWED'
    request(client, 'POST', f'/evidence/{eid}/review', 2, {'status':'REJECTED'}, expected=422)
    request(client, 'POST', f'/evidence/{eid}/review', 2, {'status':'REJECTED','review_reason':'Please provide updated file'})
    assert request(client, 'GET', '/compliance/tasks', 3)[0]['status'] == 'IN_PROGRESS'
    ev2 = request(client, 'POST', f'/compliance/tasks/{tid}/evidence', 3, evidence_data, expected=201)
    def fail_audit(mapper, connection, target):
        raise RuntimeError('simulated audit failure')
    event.listen(AuditLog, 'before_insert', fail_audit)
    try:
        assert client.post(f"/evidence/{ev2['id']}/review", headers=h(2), json={'status':'APPROVED'}).status_code == 500
    finally:
        event.remove(AuditLog, 'before_insert', fail_audit)
    with sessions() as db:
        assert db.get(Evidence, ev2['id']).status.value == 'PENDING'
        assert db.get(ComplianceTask, tid).status.value == 'UNDER_REVIEW'
    request(client, 'POST', f"/evidence/{ev2['id']}/review", 2, {'status':'APPROVED'})
    assert request(client, 'GET', '/compliance/tasks', 3)[0]['status'] == 'COMPLETED'
    case = request(client, 'POST', '/parent-cases', 3, dict(school_id=sid,title='Parent communication',description='Synthetic concern',priority='MEDIUM'), expected=201)
    cid = case['id']
    assert request(client, 'PATCH', f'/parent-cases/{cid}', 2, {'status':'CLOSED'}, expected=409)['detail'] == 'CASE_STATE_OPEN'
    request(client, 'POST', f'/parent-cases/{cid}/assign', 2, {'assigned_to':2})
    request(client, 'POST', f'/parent-cases/{cid}/escalate', 2, {'reason':'Requires additional review'})
    request(client, 'PATCH', f'/parent-cases/{cid}', 2, {'status':'IN_PROGRESS'})
    request(client, 'PATCH', f'/parent-cases/{cid}', 2, {'status':'RESOLVED','resolution':'Discussed and communicated next steps'})
    request(client, 'PATCH', f'/parent-cases/{cid}', 2, {'status':'CLOSED'})
    meeting = request(client, 'POST', '/pta/meetings', 3, dict(school_id=sid,title='Parent review',meeting_date=str(date.today()),notes='Synthetic meeting notes'), expected=201)
    action = request(client, 'POST', f"/pta/meetings/{meeting['id']}/actions", 2, dict(title='Send update',assigned_to=3,due_date=str(date.today()+timedelta(days=3))), expected=201)
    dashboard = request(client, 'GET', '/dashboard/summary', 3)
    assert dashboard['compliance_completed'] == 1 and dashboard['open_parent_cases'] == 0 and dashboard['pending_pta_actions'] == 1
    assert any(a['type'] == 'PTA_ACTION' for a in dashboard['alerts'])
    request(client, 'POST', f"/pta/actions/{action['id']}/complete", 3)
    assert request(client, 'GET', '/dashboard/summary', 4)['compliance_total'] == 0
    assert request(client, 'GET', '/parent-cases', 4) == []
    # Exercise the actual seed on an already populated database and repeat it.
    from seed_demo import seed
    from app.modules.engagement.models import ParentCase, PTAMeeting, PTAAction
    seeded = seed('Demo-only-test-password-123', sessions)
    with sessions() as db:
        tables = (User, School, Agreement, AgreementService, Milestone, ComplianceTask, Evidence, ParentCase, PTAMeeting, PTAAction, AuditLog, IdempotencyKey)
        counts = [db.scalar(select(func.count()).select_from(t)) for t in tables]
    assert seed('Different-password-not-applied-123', sessions) == seeded
    with sessions() as db:
        assert [db.scalar(select(func.count()).select_from(t)) for t in tables] == counts
    assert request(client, 'GET', '/dashboard/summary', seeded[1])['total_schools'] == 2
    assert request(client, 'GET', '/dashboard/summary', seeded[2])['total_schools'] == 1
    assert request(client, 'GET', '/dashboard/summary', seeded[2])['upcoming_renewals'] == 1
