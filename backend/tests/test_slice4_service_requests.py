"""New workflow, negative paths, rollback, and additive migration regression."""
from datetime import date, timedelta

from alembic import command
from alembic.config import Config
from sqlalchemy import event, func, inspect, select, update

from test_slice2_smoke import workspace, prepare, request, h

from app.modules.agreements.models import Agreement, AgreementStatus
from app.modules.audit.models import AuditLog
from app.modules.auth.models import User
from app.modules.service_requests.models import ServiceRequest, RequestStatus


def setup_request(client):
    sid, other, _, _, data = prepare(client)
    a = request(client, 'POST', '/agreements', body=data, expected=201)
    body = {'agreement_service_id': a['services'][0]['id'], 'title': 'Records guidance',
            'description': 'Help organizing agreed records', 'priority': 'MEDIUM'}
    request(client, 'POST', '/service-requests', 3, body, expected=409)
    request(client, 'POST', f"/agreements/{a['id']}/approve")
    return sid, other, a, body


def test_service_request_lifecycle_and_access(workspace):
    client, sessions = workspace
    sid, other, a, body = setup_request(client)
    assert client.get('/service-requests').status_code == 401
    assert request(client, 'POST', '/service-requests', 4, body, expected=404)['detail'] == 'AGREEMENT_SERVICE_NOT_FOUND'
    r = request(client, 'POST', '/service-requests', 3, body, expected=201)
    rid = r['id']
    url = f'/service-requests/{rid}'
    assert r['school_id'] == sid and r['agreement_id'] == a['id']
    assert r['status'] == 'OPEN' and r['assigned_to'] is None and r['due_date'] is None
    assert request(client, 'GET', '/service-requests', 4) == []
    assert request(client, 'GET', url, 4, expected=404)['detail'] == 'SERVICE_REQUEST_NOT_FOUND'
    assert request(client, 'GET', f'/service-requests?school_id={other}', 3) == []
    assert len(request(client, 'GET', '/service-requests?status=OPEN&limit=1', 3)) == 1
    assert request(client, 'GET', '/service-requests?offset=1', 3) == []
    due = str(date.today() + timedelta(days=2))
    assign = {'assigned_to': 2, 'due_date': due}
    request(client, 'POST', url+'/assign', 3, assign, expected=403)
    request(client, 'POST', url+'/assign', 4, assign, expected=404)
    request(client, 'POST', url+'/assign', 2, assign | {'assigned_to': 3}, expected=409)
    request(client, 'POST', url+'/assign', 2, assign | {'assigned_to': 4}, expected=409)
    request(client, 'POST', url+'/assign', 2, assign | {'assigned_to': 999}, expected=404)
    request(client, 'POST', url+'/assign', 2, assign | {'due_date': str(date.today()-timedelta(days=2))}, expected=409)
    request(client, 'PATCH', url, 2, {'status': 'CLOSED'}, expected=409)
    request(client, 'POST', url+'/assign', 2, assign, expected=200)
    request(client, 'POST', url+'/assign', 1, assign, expected=200)
    request(client, 'PATCH', url, 3, {'status': 'IN_PROGRESS'}, expected=403)
    request(client, 'PATCH', url, 2, {'status': 'IN_PROGRESS'})
    request(client, 'POST', url+'/assign', 2, assign, expected=409)
    request(client, 'PATCH', url, 2, {'status': 'RESOLVED'}, expected=422)
    request(client, 'PATCH', url, 2, {'status': 'CLOSED'}, expected=409)
    request(client, 'PATCH', url, 2, {'status': 'RESOLVED', 'resolution': 'Records reviewed and guidance provided.'})
    closed = request(client, 'PATCH', url, 2, {'status': 'CLOSED'})
    assert closed['closed_at'] and closed['due_date'] == due and closed['assigned_to'] == 2
    assert request(client, 'GET', url, 3) == closed
    request(client, 'PATCH', url, 2, {'status': 'CLOSED'}, expected=409)
    with sessions() as db:
        actions = list(db.scalars(select(AuditLog.action).where(AuditLog.entity_type == 'service_request', AuditLog.entity_id == rid).order_by(AuditLog.id)))
        assert actions == ['SERVICE_REQUEST_CREATED', 'SERVICE_REQUEST_ASSIGNED', 'SERVICE_REQUEST_ASSIGNED', 'SERVICE_REQUEST_IN_PROGRESS', 'SERVICE_REQUEST_RESOLVED', 'SERVICE_REQUEST_CLOSED']


def test_eligibility_and_atomic_rollback(workspace):
    client, sessions = workspace
    _, _, a, body = setup_request(client)
    aid = a['id']
    with sessions.begin() as db:
        db.execute(update(Agreement).where(Agreement.id == aid).values(
            start_date=date.today()-timedelta(days=100), end_date=date.today()-timedelta(days=1), renewal_date=date.today()-timedelta(days=2)))
    request(client, 'POST', '/service-requests', 3, body, expected=409)
    with sessions.begin() as db:
        db.execute(update(Agreement).where(Agreement.id == aid).values(
            start_date=date.today()+timedelta(days=1), end_date=date.today()+timedelta(days=100), renewal_date=date.today()+timedelta(days=90)))
    request(client, 'POST', '/service-requests', 3, body, expected=409)
    with sessions.begin() as db:
        db.execute(update(Agreement).where(Agreement.id == aid).values(start_date=date.today()-timedelta(days=1)))
    request(client, 'POST', '/service-requests', 3, body | {'status': 'CLOSED'}, expected=422)
    def fail_audit(*args):
        raise RuntimeError('simulated failure')
    event.listen(AuditLog, 'before_insert', fail_audit)
    try:
        assert client.post('/service-requests', headers=h(3), json=body).status_code == 500
    finally:
        event.remove(AuditLog, 'before_insert', fail_audit)
    with sessions() as db:
        assert db.scalar(select(func.count()).select_from(ServiceRequest)) == 0
    r = request(client, 'POST', '/service-requests', 3, body, expected=201)
    url = f"/service-requests/{r['id']}"
    due = str(date.today()+timedelta(days=2))
    with sessions.begin() as db:
        db.execute(update(User).where(User.id == 2).values(is_active=False))
    assert request(client, 'POST', url+'/assign', 1, {'assigned_to': 2, 'due_date': due}, expected=409)['detail'] == 'ASSIGNEE_INACTIVE'
    request(client, 'POST', url+'/assign', 1, {'assigned_to': 1, 'due_date': due})
    request(client, 'PATCH', url, 1, {'status': 'IN_PROGRESS'})
    event.listen(AuditLog, 'before_insert', fail_audit)
    try:
        assert client.patch(url, headers=h(1), json={'status': 'RESOLVED', 'resolution': 'Test rollback'}).status_code == 500
    finally:
        event.remove(AuditLog, 'before_insert', fail_audit)
    with sessions() as db:
        item = db.get(ServiceRequest, r['id'])
        assert item.status == RequestStatus.IN_PROGRESS and item.resolution is None
    # An existing request remains manageable even after the contract expires.
    with sessions.begin() as db:
        db.execute(update(Agreement).where(Agreement.id == aid).values(end_date=date.today()-timedelta(days=1), renewal_date=date.today()-timedelta(days=1), start_date=date.today()-timedelta(days=30)))
    request(client, 'PATCH', url, 1, {'status': 'RESOLVED', 'resolution': 'Completed outstanding work'})
    request(client, 'PATCH', url, 1, {'status': 'CLOSED'})


def test_additive_migration_preserves_existing_rows(workspace):
    client, sessions = workspace
    _, _, a, _ = setup_request(client)
    from app.core import database
    from pathlib import Path
    cfg = Config(str(Path(__file__).resolve().parents[1] / 'alembic.ini'))
    # No service requests exist here; safe to test downgrade on disposable DB.
    def snapshot():
        with database.engine.connect() as conn:
            return {name: conn.exec_driver_sql(f'SELECT * FROM "{name}" ORDER BY id').fetchall()
                    for name in inspect(conn).get_table_names()
                    if name not in ('alembic_version', 'service_requests', 'package_offerings', 'school_discoveries', 'launch_milestones', 'launch_dependencies','school_invitations','onboarding_evidence_links')}
    before = snapshot()
    command.downgrade(cfg, '0003_operations')
    assert 'service_requests' not in inspect(database.engine).get_table_names()
    assert snapshot() == before
    command.upgrade(cfg, 'head')
    assert snapshot() == before
    command.check(cfg)
