"""Discovery workflow, scope isolation, old API compatibility and rollback."""
from datetime import date, timedelta
from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import event, inspect
from test_slice2_smoke import workspace, prepare, request, h
from app.core import database
from app.modules.audit.models import AuditLog


def prospect(client):
    return request(client,'POST','/schools',2,dict(name='New school',city='Kannur',state='Kerala',contact_name='Promoter',contact_email='prospect@example.com',stage='ESTABLISHMENT'),expected=201)['id']


def assessment(version=0):
    return dict(expected_version=version,lead_source='Referral',promoter_objectives='Launch school',needs='Establishment guidance',constraints='Land pending',scope_fit='Fits agreed support')


def test_discovery_lifecycle(workspace):
    client, _ = workspace
    sid=prospect(client)
    url=f'/school-discoveries/{sid}'
    assert request(client,'GET',url,2)['discovery'] is None
    request(client,'GET',url,4,expected=404)
    request(client,'GET',url,3,expected=403)
    request(client,'POST',url,4,assessment(),expected=404)
    request(client,'POST',url,3,assessment(),expected=403)
    request(client,'POST',url+'/decision',2,dict(expected_version=0,decision='QUALIFIED',reason='Fits scope'),expected=409)
    r=request(client,'POST',url,2,dict(expected_version=0,lead_source='Referral'))
    assert r['discovery']['owner_id']==2 and r['discovery']['version']==1
    request(client,'POST',url,2,assessment(),expected=409)
    request(client,'POST',url,2,assessment(1)|{'needs':'x'*4001},expected=422)
    request(client,'POST',url+'/decision',2,dict(expected_version=1,decision='QUALIFIED',reason='Fits scope'),expected=409)
    request(client,'POST',f'/schools/{sid}/qualify',2,expected=409)
    r=request(client,'POST',url,2,assessment(1))
    assert r['discovery']['version']==2
    request(client,'POST',url+'/decision',2,dict(expected_version=2,decision='NURTURE',reason='Pending records'),expected=422)
    request(client,'POST',url+'/decision',2,dict(expected_version=2,decision='NURTURE',reason='Pending records',follow_up_date=str(date.today()-timedelta(days=1))),expected=422)
    r=request(client,'POST',url+'/decision',2,dict(expected_version=2,decision='NURTURE',reason='Pending records',follow_up_date=str(date.today()+timedelta(days=7))))
    assert r['school']['status']=='PROSPECT' and r['discovery']['decision']=='NURTURE'
    r=request(client,'POST',url+'/decision',2,dict(expected_version=3,decision='DECLINED',reason='Constraints'))
    assert r['school']['status']=='PROSPECT' and r['discovery']['follow_up_date'] is None
    r=request(client,'POST',url,2,assessment(4))
    assert r['discovery']['decision']=='PENDING'
    r=request(client,'POST',url+'/decision',2,dict(expected_version=5,decision='QUALIFIED',reason='Scope agreed'))
    assert r['school']['status']=='QUALIFIED' and r['discovery']['decision']=='QUALIFIED'
    request(client,'POST',url,2,assessment(6),expected=409)
    request(client,'POST',url+'/decision',2,dict(expected_version=6,decision='DECLINED',reason='Too late'),expected=409)
    assert request(client,'GET',f'/schools/{sid}',2)['status']=='QUALIFIED'
    # New qualification feeds the original commercial workflow.
    _,_,_,_,agreement=prepare(client)
    a=request(client,'POST','/agreements',2,agreement|{'school_id':sid},expected=201)
    request(client,'POST',f"/agreements/{a['id']}/approve",1)
    assert request(client,'GET',f'/schools/{sid}',2)['status']=='ONBOARDING'
    assert len(request(client,'GET',f"/milestones?agreement_id={a['id']}",2))==4
    # Legacy flow still works for schools without a discovery record.
    old=prospect(client)
    assert request(client,'POST',f'/schools/{old}/qualify',2)['status']=='QUALIFIED'


def test_discovery_rollback(workspace):
    client,_=workspace
    sid=prospect(client)
    url=f'/school-discoveries/{sid}'
    def fail(*args): raise RuntimeError('forced audit failure')
    event.listen(AuditLog,'before_insert',fail)
    try:
        assert client.post(url,headers=h(2),json=assessment()).status_code==500
    finally: event.remove(AuditLog,'before_insert',fail)
    assert request(client,'GET',url,2)['discovery'] is None
    before=request(client,'POST',url,2,assessment())
    event.listen(AuditLog,'before_insert',fail)
    try:
        assert client.post(url+'/decision',headers=h(2),json=dict(expected_version=1,decision='QUALIFIED',reason='Fits scope')).status_code==500
    finally: event.remove(AuditLog,'before_insert',fail)
    assert request(client,'GET',url,2)==before


def test_discovery_migration_preserves_rows(workspace):
    client,_=workspace
    _,_,_,pkg,agreement=prepare(client)
    request(client,'PUT',f"/package-offerings/{pkg['id']}",1,dict(target_customers='New schools',applicable_stages='ESTABLISHMENT',eligibility_criteria='Agreed scope',deliverables='Roadmap',delivery_approach='Consultation',commercial_notes='',expected_version=0))
    a=request(client,'POST','/agreements',2,agreement,expected=201)
    request(client,'POST',f"/agreements/{a['id']}/approve",1)
    cfg=Config(str(Path(__file__).resolve().parents[1]/'alembic.ini'))
    def snapshot():
        with database.engine.connect() as conn:
            return {n:conn.exec_driver_sql(f'SELECT * FROM "{n}" ORDER BY id').fetchall() for n in inspect(conn).get_table_names() if n not in ('alembic_version','school_discoveries','launch_milestones','launch_dependencies','school_invitations','onboarding_evidence_links')}
    before=snapshot()
    command.downgrade(cfg,'0005_package_offerings')
    assert 'school_discoveries' not in inspect(database.engine).get_table_names()
    assert snapshot()==before
    command.upgrade(cfg,'head')
    assert snapshot()==before
    command.check(cfg)
