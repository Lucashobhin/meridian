from datetime import datetime, timedelta, timezone
from sqlalchemy import select, update, func, event, inspect
from pathlib import Path
from alembic import command
from alembic.config import Config
from app.core import database
from test_slice2_smoke import workspace, prepare, request, h
from app.modules.auth.models import User, Role
from app.modules.schools.models import School, SchoolMembership, SchoolStatus
from app.modules.invitations.models import SchoolInvitation
from app.modules.audit.models import AuditLog
from app.core.security import verify_password

PASSWORD = 'Private-school-test-123'


def setup(client):
    sid, other, _, _, data = prepare(client)
    path = f'/school-invitations/schools/{sid}'
    a = request(client, 'POST', '/agreements', 2, data, expected=201)
    request(client, 'POST', f"/agreements/{a['id']}/approve", 1)
    return sid, other, path


def create(client, path, email='new-school@example.com', actor=2, expected=201):
    return request(client, 'POST', path, actor, {'full_name':'New School Representative','email':email}, expected=expected)


def accept(client, token, status=200, **extra):
    r = client.post('/school-invitations/accept', json={'token':token,'password':PASSWORD}|extra)
    assert r.status_code == status, (r.status_code, r.text[:400])
    return r


def test_invitation_lifecycle(workspace):
    client, sessions = workspace
    sid, other, path = setup(client)
    request(client, 'POST', path, 2, {'full_name':'New School Representative','email':'new-school@example.com','password':PASSWORD}, expected=422)
    result = create(client, path); token = result['token']; iid = result['invitation']['id']
    assert len(token) == 43 and result['invitation']['status'] == 'PENDING'
    with sessions() as db:
        row = db.get(SchoolInvitation, iid)
        assert row.token_hash != token and len(row.token_hash) == 64
        assert db.scalar(select(User.id).where(User.email == 'new-school@example.com')) is None
    listed = request(client, 'GET', path, 2)
    assert len(listed) == 1 and 'token' not in listed[0] and 'token_hash' not in listed[0]
    assert token not in str(listed)
    create(client, path, actor=1, expected=409)
    create(client, path, email='test3@example.com', expected=409)
    accept(client, token, 422, password='short')
    assert token not in accept(client, token, 422, password='short').text
    accept(client, token, 422, role='ADMIN')
    assert accept(client, token).json() == {'accepted':True}
    accept(client, token, 409)
    with sessions() as db:
        user = db.scalar(select(User).where(User.email=='new-school@example.com'))
        uid = user.id
        assert user.role == Role.SCHOOL_ADMIN and user.is_active and verify_password(PASSWORD,user.hashed_password)
        assert list(db.scalars(select(SchoolMembership.school_id).where(SchoolMembership.user_id==uid))) == [sid]
        row = db.get(SchoolInvitation, iid)
        assert row.status == 'ACCEPTED' and row.accepted_user_id == uid and row.pending_email is None
        assert db.get(School,sid).status == SchoolStatus.ONBOARDING
        assert token not in str([a.details for a in db.scalars(select(AuditLog))])
    login = client.post('/auth/login',json={'email':'new-school@example.com','password':PASSWORD})
    assert login.status_code == 200
    headers = {'Authorization':'Bearer '+login.json()['access_token']}
    assert client.get(f'/schools/{sid}',headers=headers).status_code == 200
    assert client.get(f'/schools/{other}',headers=headers).status_code == 404
    assert client.get(path,headers=headers).status_code == 403
    assert client.post(path,headers=headers,json={'full_name':'Other','email':'other@example.com'}).status_code == 403
    request(client,'POST',f'{path}/{iid}/revoke',2,expected=409)


def test_invitation_scope_expiry_and_revoke(workspace):
    client, sessions = workspace
    sid, other, path = setup(client)
    create(client,path,actor=4,expected=404)
    create(client,path,actor=3,expected=403)
    request(client,'GET',path,4,expected=404)
    create(client,f'/school-invitations/schools/{other}',actor=4,expected=409)
    r=create(client,path); iid=r['invitation']['id']; token=r['token']
    request(client,'POST',f'{path}/{iid}/revoke',4,expected=404)
    with sessions.begin() as db:
        db.execute(update(SchoolInvitation).where(SchoolInvitation.id==iid).values(expires_at=datetime.now(timezone.utc)-timedelta(days=1)))
    accept(client,token,409)
    create(client,path,expected=409)
    request(client,'POST',f'{path}/{iid}/revoke',2)
    accept(client,token,409)
    new=create(client,path); assert new['token']!=token
    with sessions.begin() as db: db.execute(update(User).where(User.id==2).values(is_active=False))
    accept(client,new['token'],409)
    request(client,'POST',f"{path}/{new['invitation']['id']}/revoke",1)
    fresh=create(client,path,actor=1)
    accept(client,fresh['token'])
    accept(client,'A'*43,409)


def test_invitation_atomicity(workspace):
    client,sessions=workspace
    sid,other,path=setup(client)
    def fail(*args): raise RuntimeError('Simulated audit failure')
    event.listen(AuditLog,'before_insert',fail)
    try: assert client.post(path,headers=h(2),json={'full_name':'New School Representative','email':'new-school@example.com'}).status_code==500
    finally: event.remove(AuditLog,'before_insert',fail)
    assert request(client,'GET',path,2)==[]
    r=create(client,path); iid=r['invitation']['id']
    event.listen(AuditLog,'before_insert',fail)
    try: accept(client,r['token'],500)
    finally: event.remove(AuditLog,'before_insert',fail)
    with sessions() as db:
        assert db.get(SchoolInvitation,iid).status=='PENDING'
        assert db.scalar(select(User.id).where(User.email=='new-school@example.com')) is None
        assert db.scalar(select(func.count()).select_from(SchoolMembership).where(SchoolMembership.school_id==sid))==2
    accept(client,r['token'])


def test_invitation_migration_preserves_existing_records(workspace):
    client,_=workspace
    setup(client)
    cfg=Config(str(Path(__file__).resolve().parents[1]/'alembic.ini'))
    def snapshot():
        with database.engine.connect() as conn:
            return {n:conn.exec_driver_sql(f'SELECT * FROM "{n}" ORDER BY id').fetchall() for n in inspect(conn).get_table_names() if n not in ('alembic_version','school_invitations','onboarding_evidence_links')}
    before=snapshot()
    command.downgrade(cfg,'0007_establishment')
    assert 'school_invitations' not in inspect(database.engine).get_table_names()
    assert snapshot()==before
    command.upgrade(cfg,'head')
    assert snapshot()==before
    command.check(cfg)
