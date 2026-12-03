"""Independent launch lifecycle, scope, evidence, rollback and migration tests."""
from datetime import date,timedelta
from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import event,inspect,update
from test_slice2_smoke import workspace,prepare,request,h
from app.core import database
from app.modules.audit.models import AuditLog
from app.modules.agreements.models import Agreement
from app.modules.schools.models import School,SchoolStage


def setup(client):
    sid,other,_,_,data=prepare(client)
    svc=request(client,'POST','/catalog/services',body=dict(name='Demo | Establishment Guidance',description='Coordinate readiness',category='Establishment',provider_responsibility='Coordinate',school_responsibility='Obtain records',exclusions='No approval guarantee'),expected=201)
    pkg=request(client,'POST','/catalog/packages',body=dict(name='Establishment',description='Launch support',annual_fee='1000000',service_ids=[svc['id']],support_limits='Agreed scope',exclusions='No approval guarantee'),expected=201)
    a=request(client,'POST','/agreements',2,data|{'package_id':pkg['id']},expected=201)
    body=dict(agreement_service_id=a['services'][0]['id'],title='Infrastructure review',phase='Infrastructure',guidance='Agree evidence with promoter',owner_id=3,coordinator_id=2,due_date=str(date.today()+timedelta(days=5)))
    path=f'/establishment/{sid}'
    request(client,'POST',path+'/milestones',2,body,expected=409)
    request(client,'POST',f"/agreements/{a['id']}/approve",1)
    return sid,other,a,path,body


def test_launch_lifecycle(workspace):
    client,sessions=workspace
    sid,other,a,path,body=setup(client); url=path+'/milestones'
    assert request(client,'GET',path,3)['readiness']=='NOT_PLANNED'
    request(client,'GET',path,4,expected=404)
    request(client,'POST',url,3,body,expected=403)
    request(client,'POST',url,4,body,expected=404)
    request(client,'POST',url,2,body|{'owner_id':4},expected=409)
    request(client,'POST',url,2,body|{'coordinator_id':3},expected=409)
    request(client,'POST',url,2,body|{'due_date':str(date.today()+timedelta(days=100))},expected=409)
    request(client,'POST',url,2,body|{'dependencies':[999]},expected=409)
    request(client,'POST',url,2,body|{'requires_evidence':True},expected=422)
    r=request(client,'POST',url,2,body,expected=201); first=r['milestones'][0]
    r=request(client,'POST',url,2,body|{'title':'Safety evidence review','dependencies':[first['id']],'requires_evidence':True,'evidence_requirement':'Agreed supporting document'},expected=201)
    second=r['milestones'][1]
    def move(m,status,actor=2,expected=200):
        return request(client,'POST',f"{url}/{m['id']}/transition",actor,dict(expected_version=m['version'],status=status,note='Agreed update'),expected=expected)
    move(second,'IN_PROGRESS',expected=409)
    move(first,'COMPLETED',expected=409)
    move(first,'IN_PROGRESS',actor=3,expected=403)
    r=move(first,'BLOCKED'); assert r['blocked_count']==1 and r['readiness']=='NOT_READY'
    move(first,'IN_PROGRESS',expected=409)
    r=move(r['milestones'][0],'IN_PROGRESS'); assert r['blocked_count']==0
    r=move(r['milestones'][0],'COMPLETED'); assert r['completed_required']==1
    r=move(r['milestones'][1],'IN_PROGRESS'); second=r['milestones'][1]
    move(second,'COMPLETED',expected=409)
    task=request(client,'POST','/compliance/tasks',2,dict(agreement_service_id=body['agreement_service_id'],title='Safety evidence',description='Agreed record',assigned_to=3,due_date=body['due_date'],requires_evidence=True),expected=201)
    edit={k:v for k,v in body.items() if k!='agreement_service_id'}|dict(title=second['title'],requires_evidence=True,evidence_requirement='Agreed supporting document',evidence_task_id=task['id'],expected_version=second['version'])
    request(client,'PUT',f"{url}/{second['id']}",2,edit|{'evidence_task_id':999},expected=409)
    r=request(client,'PUT',f"{url}/{second['id']}",2,edit); second=r['milestones'][1]
    move(second,'COMPLETED',expected=409)
    ev=request(client,'POST',f"/compliance/tasks/{task['id']}/evidence",3,dict(original_filename='example.txt',content_type='text/plain',content_base64='ZGVtbyBmaWxl'),expected=201)
    request(client,'POST',f"/evidence/{ev['id']}/review",2,{'status':'APPROVED'})
    assert request(client,'GET',path,3)['milestones'][1]['evidence_ready']
    r=move(second,'COMPLETED'); assert r['readiness']=='CHECKPOINTS_COMPLETE' and r['completed_required']==2
    move(r['milestones'][1],'IN_PROGRESS',expected=409)
    assert request(client,'GET',f'/schools/{sid}',3)['status']=='ONBOARDING'
    assert request(client,'GET',f'/schools/{sid}',3)['stage']=='ESTABLISHMENT'
    ms=request(client,'GET',f'/milestones?school_id={sid}',2); assert len(ms)==4 and all(m['status']=='PENDING' for m in ms)
    for m in ms: request(client,'POST',f"/milestones/{m['id']}/complete",2,{'completion_note':'Original onboarding complete'})
    assert request(client,'GET',f'/schools/{sid}',3)['status']=='ACTIVE'
    assert request(client,'GET',path,3)['readiness']=='CHECKPOINTS_COMPLETE'


def test_eligibility_and_rollback(workspace):
    client,sessions=workspace
    sid,other,a,path,body=setup(client); url=path+'/milestones'
    def fail(*args): raise RuntimeError('forced audit failure')
    event.listen(AuditLog,'before_insert',fail)
    try: assert client.post(url,headers=h(2),json=body).status_code==500
    finally: event.remove(AuditLog,'before_insert',fail)
    assert request(client,'GET',path,2)['milestones']==[]
    first=request(client,'POST',url,2,body,expected=201)['milestones'][0]; before=request(client,'GET',path,2)
    event.listen(AuditLog,'before_insert',fail)
    try:
        assert client.post(url,headers=h(2),json=body|{'dependencies':[first['id']]}).status_code==500
        assert client.post(f"{url}/{first['id']}/transition",headers=h(2),json=dict(expected_version=1,status='IN_PROGRESS',note='Work')).status_code==500
    finally: event.remove(AuditLog,'before_insert',fail)
    assert request(client,'GET',path,2)==before
    with sessions.begin() as db: db.execute(update(School).where(School.id==sid).values(stage=SchoolStage.OPERATIONAL))
    request(client,'POST',url,2,body,expected=409)
    assert not request(client,'GET',path,2)['contracts'][0]['writable']
    with sessions.begin() as db:
        db.execute(update(School).where(School.id==sid).values(stage=SchoolStage.ESTABLISHMENT))
        db.execute(update(Agreement).where(Agreement.id==a['id']).values(end_date=date.today()-timedelta(days=1),renewal_date=date.today()-timedelta(days=2)))
    request(client,'POST',url,2,body,expected=409)
    assert not request(client,'GET',path,2)['contracts'][0]['writable']


def test_launch_migration_preserves_rows(workspace):
    client,_=workspace; setup(client)
    cfg=Config(str(Path(__file__).resolve().parents[1]/'alembic.ini'))
    def snapshot():
        with database.engine.connect() as conn:
            return {n:conn.exec_driver_sql(f'SELECT * FROM "{n}" ORDER BY id').fetchall() for n in inspect(conn).get_table_names() if n not in ('alembic_version','launch_milestones','launch_dependencies','school_invitations','onboarding_evidence_links')}
    before=snapshot(); command.downgrade(cfg,'0006_school_discovery')
    assert 'launch_milestones' not in inspect(database.engine).get_table_names()
    assert snapshot()==before
    command.upgrade(cfg,'head'); assert snapshot()==before; command.check(cfg)


def test_non_establishment_contract_denied(workspace):
    client,_=workspace
    sid,other,_,_,data=prepare(client)
    a=request(client,'POST','/agreements',2,data,expected=201)
    request(client,'POST',f"/agreements/{a['id']}/approve",1)
    path=f'/establishment/{sid}'
    assert request(client,'GET',path,2)['contracts']==[]
    body=dict(agreement_service_id=a['services'][0]['id'],title='Out of scope',phase='Setup',guidance='Test',owner_id=3,coordinator_id=2,due_date=str(date.today()))
    request(client,'POST',path+'/milestones',2,body,expected=409)
    assert len(request(client,'GET',f'/milestones?school_id={sid}',2))==4
