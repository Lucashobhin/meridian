"""Stage templates, evidence/portal rules, legacy compatibility, migration and rollback."""
from datetime import date,timedelta
from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import select,update,delete,event,inspect,insert
from app.core import database
from app.modules.audit.models import AuditLog
from app.modules.auth.models import User,Role
from app.modules.schools.models import School,SchoolMembership
from app.modules.onboarding.models import Milestone,OnboardingEvidenceLink
from app.modules.onboarding.service import TEMPLATES
from test_slice2_smoke import workspace,prepare,request,h


def approve(client,data):
    a=request(client,'POST','/agreements',2,data,expected=201)
    request(client,'POST',f"/agreements/{a['id']}/approve")
    ms=request(client,'GET',f"/milestones?agreement_id={a['id']}",2)
    return a,{m['code']:m for m in ms}


def test_new_manual_templates(workspace):
    client,sessions=workspace
    sid,_,_,_,data=prepare(client)
    a,ms=approve(client,data)
    assert list(ms)==['V2_NEW_KICKOFF','V2_NEW_PORTAL','V2_NEW_PLAN','V2_NEW_READY']
    assert all(m['is_required'] for m in ms.values())
    assert request(client,'GET',f'/schools/{sid}')['status']=='ONBOARDING'
    for i,m in enumerate(ms.values()):
        request(client,'POST',f"/milestones/{m['id']}/complete",2,{},expected=200)
        assert request(client,'GET',f'/schools/{sid}')['status']==('ACTIVE' if i==3 else 'ONBOARDING')
    assert request(client,'GET',f'/schools/{sid}')['stage']=='ESTABLISHMENT'


def test_new_guidance_uses_agreement_snapshot(workspace):
    client,sessions=workspace
    from app.modules.catalog.models import Service
    sid,_,svc,_,data=prepare(client)
    # Snapshot name matters, not package title or later catalog edits.
    with sessions.begin() as db: db.execute(update(Service).where(Service.id==svc['id']).values(name='Demo | Establishment Guidance'))
    a=request(client,'POST','/agreements',2,data,expected=201)
    with sessions.begin() as db: db.execute(update(Service).where(Service.id==svc['id']).values(name='Renamed service'))
    request(client,'POST',f"/agreements/{a['id']}/approve")
    ms=request(client,'GET',f"/milestones?agreement_id={a['id']}")
    assert [m['code'] for m in ms]==['V2_NEW_KICKOFF','V2_NEW_PORTAL','V2_NEW_ROADMAP','V2_NEW_READY']
    for m in ms: request(client,'POST',f"/milestones/{m['id']}/complete",2,{})
    assert request(client,'GET',f'/schools/{sid}')['status']=='ACTIVE'


def task(client,a,assignee=3,evidence=True):
    return request(client,'POST','/compliance/tasks',2,dict(agreement_service_id=a['services'][0]['id'],title='Baseline review',description='Agreed initial documentation',assigned_to=assignee,due_date=str(date.today()),requires_evidence=evidence),expected=201)['id']


def submit(client,tid,actor=3):
    return request(client,'POST',f'/compliance/tasks/{tid}/evidence',actor,dict(original_filename='demo.txt',content_type='text/plain',content_base64='ZGVtbyBmaWxl'),expected=201)['id']


def test_operational_completion_gates(workspace):
    client,sessions=workspace
    sid,other,_,_,data=prepare(client)
    with sessions.begin() as db:
        db.execute(update(School).where(School.id==sid).values(stage='OPERATIONAL'))
        db.execute(delete(SchoolMembership).where(SchoolMembership.school_id==sid,SchoolMembership.user_id==3))
    a,ms=approve(client,data)
    assert list(ms)==['V2_OP_DISCOVERY','V2_OP_PORTAL','V2_OP_BASELINE','V2_OP_CALENDAR','V2_OP_READY']
    def complete(code,body=None,actor=2,expected=200):
        return request(client,'POST',f"/milestones/{ms[code]['id']}/complete",actor,{'completion_note':'Agreed review'}|(body or {}),expected=expected)
    assert complete('V2_OP_PORTAL',expected=409)['detail']=='ASSIGNED_ACTIVE_SCHOOL_ADMIN_REQUIRED'
    request(client,'POST',f'/schools/{sid}/memberships',body={'user_id':3},expected=201)
    with sessions.begin() as db: db.execute(update(User).where(User.id==3).values(is_active=False))
    assert complete('V2_OP_PORTAL',expected=409)['detail']=='ASSIGNED_ACTIVE_SCHOOL_ADMIN_REQUIRED'
    with sessions.begin() as db: db.execute(update(User).where(User.id==3).values(is_active=True))
    complete('V2_OP_PORTAL')
    complete('V2_OP_DISCOVERY',actor=3,expected=403)
    complete('V2_OP_DISCOVERY',actor=4,expected=404)
    complete('V2_OP_DISCOVERY'); complete('V2_OP_CALENDAR'); complete('V2_OP_READY')
    assert request(client,'GET',f'/schools/{sid}')['status']=='ONBOARDING'
    assert complete('V2_OP_BASELINE',expected=409)['detail']=='APPROVED_BASELINE_EVIDENCE_REQUIRED'
    no=task(client,a,evidence=False)
    request(client,'PATCH',f'/compliance/tasks/{no}',2,{'status':'COMPLETED'})
    complete('V2_OP_BASELINE',{'evidence_task_id':no},expected=409)
    tid=task(client,a)
    complete('V2_OP_BASELINE',{'evidence_task_id':tid},expected=409)
    eid=submit(client,tid)
    complete('V2_OP_BASELINE',{'evidence_task_id':tid},expected=409)
    request(client,'POST',f'/evidence/{eid}/review',2,{'status':'REJECTED','review_reason':'Incomplete'})
    complete('V2_OP_BASELINE',{'evidence_task_id':tid},expected=409)
    eid=submit(client,tid)
    request(client,'POST',f'/evidence/{eid}/review',2,{'status':'APPROVED'})
    # Another agreement's approved evidence is rejected, even when actor is admin.
    request(client,'POST',f'/schools/{other}/memberships',body={'user_id':2},expected=201)
    request(client,'POST',f'/schools/{other}/qualify')
    other_a,_=approve(client,data|{'school_id':other})
    foreign_task=task(client,other_a,assignee=2)
    foreign_eid=submit(client,foreign_task,actor=2)
    request(client,'POST',f'/evidence/{foreign_eid}/review',2,{'status':'APPROVED'})
    complete('V2_OP_BASELINE',{'evidence_task_id':foreign_task},actor=1,expected=409)
    def fail(*args): raise RuntimeError('simulated audit failure')
    event.listen(AuditLog,'before_insert',fail)
    try: assert client.post(f"/milestones/{ms['V2_OP_BASELINE']['id']}/complete",headers=h(2),json={'completion_note':'Agreed review','evidence_task_id':tid}).status_code==500
    finally: event.remove(AuditLog,'before_insert',fail)
    with sessions() as db:
        assert db.get(Milestone,ms['V2_OP_BASELINE']['id']).status.value=='PENDING'
        assert db.scalar(select(OnboardingEvidenceLink.id)) is None
        assert db.get(School,sid).status.value=='ONBOARDING'
    result=complete('V2_OP_BASELINE',{'evidence_task_id':tid}); assert result['evidence_task_id']==tid
    assert request(client,'GET',f'/schools/{sid}')['status']=='ACTIVE'
    assert [m for m in request(client,'GET',f"/milestones?agreement_id={a['id']}",3) if m['code']=='V2_OP_BASELINE'][0]['evidence_task_id']==tid
    complete('V2_OP_BASELINE',{'evidence_task_id':tid},expected=409)


def test_legacy_rows_and_completion(workspace):
    client,sessions=workspace
    sid,_,_,_,data=prepare(client)
    a,_=approve(client,data)
    # Reconstruct actual pre-release rows using the original template values.
    with sessions.begin() as db:
        db.execute(delete(Milestone).where(Milestone.agreement_id==a['id']))
        db.execute(insert(Milestone),[dict(agreement_id=a['id'],code=c,title=t,description=d,due_date=date.today(),is_required=True) for c,t,d,_ in TEMPLATES])
        db.execute(delete(SchoolMembership).where(SchoolMembership.school_id==sid,SchoolMembership.user_id==3))
    ms=request(client,'GET',f"/milestones?agreement_id={a['id']}")
    request(client,'POST',f"/milestones/{ms[0]['id']}/complete",2,{},expected=422)
    for m in ms: request(client,'POST',f"/milestones/{m['id']}/complete",2,{'completion_note':'Legacy checklist'})
    assert request(client,'GET',f'/schools/{sid}')['status']=='ACTIVE'
    cfg=Config(str(Path(__file__).resolve().parents[1]/'alembic.ini'))
    def snapshot():
        with database.engine.connect() as conn:
            return {n:conn.exec_driver_sql(f'SELECT * FROM "{n}" ORDER BY id').fetchall() for n in inspect(conn).get_table_names() if n not in ('alembic_version','onboarding_evidence_links')}
    before=snapshot(); command.downgrade(cfg,'0008_school_invitations'); assert snapshot()==before
    command.upgrade(cfg,'head'); assert snapshot()==before; command.check(cfg)
