"""Offerings: role isolation, optimistic version checks, audit rollback and migration preservation."""
from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import event, inspect, select, update
from test_slice2_smoke import workspace, prepare, request, h
from app.core import database
from app.modules.audit.models import AuditLog
from app.modules.auth.models import User, Role
from app.modules.catalog.models import Package
from app.modules.package_offerings.models import PackageOffering


def payload(version=0):
    return dict(target_customers='Prospective school promoters', applicable_stages='ESTABLISHMENT',
                eligibility_criteria='Mutually agreed scope', deliverables='Agreed service roadmap',
                delivery_approach='Scheduled consultations', commercial_notes='Subject to contract', expected_version=version)


def test_offering_lifecycle_and_roles(workspace):
    client, sessions = workspace
    sid, _, _, pkg, agreement = prepare(client)
    url = f"/package-offerings/{pkg['id']}"
    a = request(client, 'POST', '/agreements', 2, agreement, expected=201)
    before = request(client, 'GET', f"/agreements/{a['id']}", 2)
    preflight = client.options(url, headers={'Origin':'http://127.0.0.1:5173','Access-Control-Request-Method':'PUT','Access-Control-Request-Headers':'Authorization,Content-Type'})
    assert preflight.status_code == 200 and 'PUT' in preflight.headers['access-control-allow-methods']
    assert client.get(url).status_code == 401
    request(client, 'GET', url, 3, expected=403)
    request(client, 'PUT', url, 2, payload(), expected=403)
    request(client, 'PUT', url, 3, payload(), expected=403)
    request(client, 'GET', '/package-offerings/999999', 2, expected=404)
    request(client, 'PUT', '/package-offerings/999999', 1, payload(), expected=404)
    empty = request(client, 'GET', url, 2)
    assert empty['offering'] is None and empty['package'] == pkg
    assert len(empty['services']) == 1
    for invalid in ({'eligibility_criteria':'  '}, {'applicable_stages':'UNKNOWN'}, {'deliverables':'x'*4001}, {'expected_version':-1}, {'expected_version':True}, {'unexpected':'secret-marker'}):
        response = request(client, 'PUT', url, 1, payload() | invalid, expected=422)
        assert 'secret-marker' not in str(response)
    v1 = request(client, 'PUT', url, 1, payload())
    assert v1['offering']['version'] == 1 and v1['offering']['updated_by'] == 1
    assert request(client, 'GET', url, 2) == v1
    assert request(client, 'PUT', url, 1, payload(), expected=409)['detail'] == 'OFFERING_VERSION_CONFLICT'
    v2 = request(client, 'PUT', url, 1, payload(1) | {'applicable_stages':'BOTH'})
    assert v2['offering']['version'] == 2 and v2['offering']['id'] == v1['offering']['id']
    assert request(client, 'PUT', url, 1, payload(1), expected=409)['detail'] == 'OFFERING_VERSION_CONFLICT'
    assert request(client, 'GET', f"/agreements/{a['id']}", 2) == before
    with sessions.begin() as db:
        logs = list(db.scalars(select(AuditLog).where(AuditLog.entity_type=='package_offering').order_by(AuditLog.id)))
        assert [l.action for l in logs] == ['PACKAGE_OFFERING_CREATED','PACKAGE_OFFERING_UPDATED']
        db.execute(update(Package).where(Package.id==pkg['id']).values(annual_fee=123))
        db.execute(update(User).where(User.id==2).values(is_active=False))
    request(client,'GET',url,2,expected=401)
    assert request(client,'GET',url,1)['package']['annual_fee'] == '123.00'
    assert request(client, 'GET', f"/agreements/{a['id']}", 1) == before
    # Existing lifecycle remains available with the new offering installed.
    request(client, 'POST', f"/agreements/{a['id']}/approve", 1)


def test_offering_atomic_rollback(workspace):
    client, sessions = workspace
    _, _, _, pkg, _ = prepare(client)
    url = f"/package-offerings/{pkg['id']}"
    def fail(*args):
        raise RuntimeError('forced audit failure')
    event.listen(AuditLog, 'before_insert', fail)
    try:
        assert client.put(url, headers=h(1), json=payload()).status_code == 500
    finally:
        event.remove(AuditLog, 'before_insert', fail)
    assert request(client,'GET',url,1)['offering'] is None
    v1 = request(client,'PUT',url,1,payload())
    event.listen(AuditLog, 'before_insert', fail)
    try:
        assert client.put(url,headers=h(1),json=payload(1)|{'deliverables':'Changed'}).status_code == 500
    finally:
        event.remove(AuditLog,'before_insert',fail)
    assert request(client,'GET',url,1) == v1


def test_offering_migration_preserves_rows(workspace):
    client, sessions = workspace
    _,_,_,pkg,agreement = prepare(client)
    a=request(client,'POST','/agreements',2,agreement,expected=201)
    request(client,'POST',f"/agreements/{a['id']}/approve",1)
    request(client,'POST','/service-requests',3,{'agreement_service_id':a['services'][0]['id'],'title':'Existing request','description':'Preserve this request','priority':'MEDIUM'},expected=201)
    cfg=Config(str(Path(__file__).resolve().parents[1]/'alembic.ini'))
    def snapshot():
        with database.engine.connect() as conn:
            return {n: conn.exec_driver_sql(f'SELECT * FROM "{n}" ORDER BY id').fetchall() for n in inspect(conn).get_table_names() if n not in ('alembic_version','package_offerings','school_discoveries','launch_milestones','launch_dependencies','school_invitations','onboarding_evidence_links')}
    before=snapshot()
    command.downgrade(cfg,'0004_service_requests')
    assert 'package_offerings' not in inspect(database.engine).get_table_names()
    assert snapshot()==before
    command.upgrade(cfg,'head')
    assert snapshot()==before
    command.check(cfg)
