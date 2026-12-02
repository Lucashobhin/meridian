"""Independent establishment project records; never write School or onboarding milestones."""
from datetime import date
from sqlalchemy import func, select
from app.core.domain import DomainError, explain_actor
from app.core.operations import transaction, lock_school, scope, insert_if, update_if, audit, target_allowed, explain_target
from app.modules.agreements.models import Agreement, AgreementService, AgreementStatus
from app.modules.auth.models import User, Role
from app.modules.compliance.models import ComplianceTask, Evidence, TaskStatus, EvidenceStatus
from app.modules.schools.models import School, SchoolStage, SchoolStatus, SchoolMembership
from app.modules.schools.service import ALL_ROLES, PROVIDER_ROLES, get_school
from app.modules.establishment.models import LaunchMilestone as M, LaunchDependency as D
from app.modules.establishment.schemas import Roadmap, Contract, Member, MilestoneResponse


def service_match():
    # Interim compatibility with existing named service snapshots, not package names.
    return func.lower(func.trim(AgreementService.service_name)).in_(['establishment guidance','demo | establishment guidance'])


def contracts_query(school_id):
    return (select(AgreementService, Agreement).join(Agreement, AgreementService.agreement_id == Agreement.id)
            .where(Agreement.school_id == school_id, Agreement.status == AgreementStatus.APPROVED, service_match()))


def valid_contract(school_id, service_id, due=None):
    today = date.today()
    stmt = (select(AgreementService.id).join(Agreement, AgreementService.agreement_id == Agreement.id).join(School, Agreement.school_id == School.id)
            .where(AgreementService.id == service_id, School.id == school_id, School.stage == SchoolStage.ESTABLISHMENT,
                   School.status.in_((SchoolStatus.ONBOARDING,SchoolStatus.ACTIVE)), Agreement.status == AgreementStatus.APPROVED,
                   Agreement.start_date <= today, Agreement.end_date >= today, service_match()))
    if due is not None:
        stmt = stmt.where(Agreement.start_date <= due, Agreement.end_date >= due)
    return stmt.exists()


def evidence_ready(service_id, task_id):
    return (select(ComplianceTask.id).where(ComplianceTask.id == task_id, ComplianceTask.agreement_service_id == service_id,
            ComplianceTask.requires_evidence.is_(True), ComplianceTask.status == TaskStatus.COMPLETED,
            select(Evidence.id).where(Evidence.task_id == ComplianceTask.id, Evidence.status == EvidenceStatus.APPROVED).exists()).exists())


def dependencies_done(item_id):
    return ~select(D.id).join(M, D.prerequisite_id == M.id).where(D.milestone_id == item_id, M.status != 'COMPLETED').exists()


def view(db, actor_id, school_id):
    school = get_school(db, actor_id, school_id)
    today = date.today()
    contracts = [Contract(id=s.id, agreement_id=a.id, service_name=s.service_name,start_date=a.start_date,end_date=a.end_date,
                 writable=school.stage == SchoolStage.ESTABLISHMENT and school.status in (SchoolStatus.ONBOARDING,SchoolStatus.ACTIVE) and a.start_date <= today <= a.end_date)
                 for s,a in db.execute(contracts_query(school_id).order_by(AgreementService.id))]
    ids = [c.id for c in contracts]
    items = list(db.scalars(select(M).where(M.agreement_service_id.in_(ids)).order_by(M.id).execution_options(populate_existing=True)))
    deps = {}
    for mid,pid in db.execute(select(D.milestone_id,D.prerequisite_id).where(D.milestone_id.in_([m.id for m in items])).order_by(D.prerequisite_id)):
        deps.setdefault(mid,[]).append(pid)
    result = [MilestoneResponse(**{k:getattr(m,k) for k in MilestoneResponse.model_fields if k not in ('dependencies','evidence_ready')},
              dependencies=deps.get(m.id,[]), evidence_ready=not m.requires_evidence or bool(db.scalar(select(evidence_ready(m.agreement_service_id,m.evidence_task_id))))) for m in items]
    # Return only school members, the current actor, and previously assigned owners/coordinators; no email or global directory.
    user_ids = {actor_id,*(m.owner_id for m in items),*(m.coordinator_id for m in items)}
    members = [Member(id=u.id,full_name=u.full_name,role=u.role.value) for u in db.scalars(select(User).where(
        (User.id.in_(user_ids)) | (User.id.in_(select(SchoolMembership.user_id).where(SchoolMembership.school_id==school_id)) & User.is_active.is_(True))).order_by(User.full_name,User.id))]
    required = [m for m in result if m.is_required]
    completed = sum(m.status=='COMPLETED' and m.evidence_ready for m in required)
    return Roadmap(contracts=contracts,milestones=result,members=members,required_count=len(required),completed_required=completed,
                   blocked_count=sum(m.status=='BLOCKED' for m in result),readiness='NOT_PLANNED' if not required else 'CHECKPOINTS_COMPLETE' if completed==len(required) else 'NOT_READY')


def lookup(db, school_id, item_id):
    item = db.scalar(select(M).join(AgreementService, M.agreement_service_id==AgreementService.id).join(Agreement,AgreementService.agreement_id==Agreement.id)
                     .where(M.id==item_id, Agreement.school_id==school_id).execution_options(populate_existing=True))
    if item is None: raise DomainError('LAUNCH_MILESTONE_NOT_FOUND',404)
    return item


def validate_contract(db, school_id, service_id, due):
    if not db.scalar(select(valid_contract(school_id,service_id))):
        raise DomainError('LAUNCH_CONTRACT_NOT_ELIGIBLE',409)
    if not db.scalar(select(valid_contract(school_id,service_id,due))):
        raise DomainError('LAUNCH_DUE_OUTSIDE_AGREEMENT',409)


def check_fields(db, school_id, service_id, data, item_id=None):
    validate_contract(db,school_id,service_id,data.due_date)
    explain_target(db,data.owner_id,school_id,ALL_ROLES)
    explain_target(db,data.coordinator_id,school_id,PROVIDER_ROLES)
    if data.evidence_task_id is not None:
        if not db.scalar(select(ComplianceTask.id).where(ComplianceTask.id==data.evidence_task_id,ComplianceTask.agreement_service_id==service_id,ComplianceTask.requires_evidence.is_(True))):
            raise DomainError('LAUNCH_EVIDENCE_TASK_NOT_ELIGIBLE',409)
        stmt=select(M.id).where(M.evidence_task_id==data.evidence_task_id)
        if item_id is not None: stmt=stmt.where(M.id!=item_id)
        if db.scalar(stmt) is not None: raise DomainError('LAUNCH_EVIDENCE_TASK_ALREADY_LINKED',409)


def field_conditions(school_id,service_id,data,item_id=None):
    conditions=[valid_contract(school_id,service_id,data.due_date),target_allowed(data.owner_id,school_id,ALL_ROLES),target_allowed(data.coordinator_id,school_id,PROVIDER_ROLES)]
    if data.evidence_task_id is not None:
        conditions.append(select(ComplianceTask.id).where(ComplianceTask.id==data.evidence_task_id,ComplianceTask.agreement_service_id==service_id,ComplianceTask.requires_evidence.is_(True)).exists())
        stmt=select(M.id).where(M.evidence_task_id==data.evidence_task_id)
        if item_id is not None: stmt=stmt.where(M.id!=item_id)
        conditions.append(~stmt.exists())
    return conditions


def conflict(db,actor_id,school_id,item_id=None,expected=None,data=None,service_id=None):
    db.rollback(); explain_actor(db,actor_id,PROVIDER_ROLES); get_school(db,actor_id,school_id)
    if item_id is not None:
        item=lookup(db,school_id,item_id)
        if item.version!=expected: raise DomainError('LAUNCH_VERSION_CONFLICT',409)
        if item.status=='COMPLETED': raise DomainError('LAUNCH_ALREADY_COMPLETED',409)
    if data is not None: check_fields(db,school_id,service_id,data,item_id)
    raise DomainError('LAUNCH_CONDITIONS_CHANGED',409)


def create(db,actor_id,school_id,data):
    with transaction(db):
        lock_school(db,actor_id,school_id,PROVIDER_ROLES,extra_users=(data.owner_id,data.coordinator_id))
        check_fields(db,school_id,data.agreement_service_id,data)
        # Dependencies refer only to existing checkpoints in the same contracted service. Immutable edges prevent cycles.
        ids=list(db.scalars(select(M.id).where(M.id.in_(data.dependencies),M.agreement_service_id==data.agreement_service_id)))
        if set(ids)!=set(data.dependencies): raise DomainError('LAUNCH_DEPENDENCY_NOT_ELIGIBLE',409)
        dep_checks=[select(M.id).where(M.id==i,M.agreement_service_id==data.agreement_service_id).exists() for i in ids]
        item_id=insert_if(db,M,data.model_dump(exclude={'dependencies'})|{'created_by':actor_id},scope(actor_id,school_id),*field_conditions(school_id,data.agreement_service_id,data),*dep_checks)
        if item_id is None: conflict(db,actor_id,school_id,data=data,service_id=data.agreement_service_id)
        for i in ids:
            inserted=insert_if(db,D,{'milestone_id':item_id,'prerequisite_id':i},scope(actor_id,school_id),select(M.id).where(M.id==i,M.agreement_service_id==data.agreement_service_id).exists())
            if inserted is None: conflict(db,actor_id,school_id)
        audit(db,actor_id,school_id,'LAUNCH_MILESTONE_CREATED','launch_milestone',item_id,dependencies=ids)
        result=view(db,actor_id,school_id)
    return result


def edit(db,actor_id,school_id,item_id,data):
    with transaction(db):
        lock_school(db,actor_id,school_id,PROVIDER_ROLES,extra_users=(data.owner_id,data.coordinator_id))
        item=lookup(db,school_id,item_id)
        if item.version!=data.expected_version: raise DomainError('LAUNCH_VERSION_CONFLICT',409)
        if item.status=='COMPLETED': raise DomainError('LAUNCH_ALREADY_COMPLETED',409)
        service_id=item.agreement_service_id
        check_fields(db,school_id,service_id,data,item_id)
        changed=update_if(db,M,item_id,data.model_dump(exclude={'expected_version'})|{'version':data.expected_version+1},M.version==data.expected_version,M.status!='COMPLETED',M.agreement_service_id==service_id,scope(actor_id,school_id),*field_conditions(school_id,service_id,data,item_id))
        if changed is None: conflict(db,actor_id,school_id,item_id,data.expected_version,data,service_id)
        audit(db,actor_id,school_id,'LAUNCH_MILESTONE_EDITED','launch_milestone',item_id,version=data.expected_version+1)
        result=view(db,actor_id,school_id)
    return result


def transition(db,actor_id,school_id,item_id,data):
    with transaction(db):
        lock_school(db,actor_id,school_id)
        item=lookup(db,school_id,item_id)
        if item.version!=data.expected_version: raise DomainError('LAUNCH_VERSION_CONFLICT',409)
        if item.status=='COMPLETED': raise DomainError('LAUNCH_ALREADY_COMPLETED',409)
        service_id=item.agreement_service_id
        validate_contract(db,school_id,service_id,item.due_date)
        conditions=[M.version==data.expected_version,M.status==item.status,M.agreement_service_id==service_id,scope(actor_id,school_id),valid_contract(school_id,service_id,item.due_date)]
        target=data.status
        if target in ('IN_PROGRESS','COMPLETED'):
            if not db.scalar(select(dependencies_done(item_id))): raise DomainError('LAUNCH_DEPENDENCIES_INCOMPLETE',409)
            conditions.append(dependencies_done(item_id))
        if target=='COMPLETED':
            if item.status!='IN_PROGRESS': raise DomainError('LAUNCH_START_WORK_FIRST',409)
            if item.requires_evidence:
                if not db.scalar(select(evidence_ready(service_id,item.evidence_task_id))): raise DomainError('LAUNCH_APPROVED_EVIDENCE_REQUIRED',409)
                conditions.append(evidence_ready(service_id,item.evidence_task_id))
        values=dict(status=target,blocker=data.note if target=='BLOCKED' else '',progress_note=data.note,version=data.expected_version+1,
                    completed_by=actor_id if target=='COMPLETED' else None,completed_at=func.now() if target=='COMPLETED' else None)
        changed=update_if(db,M,item_id,values,*conditions)
        if changed is None:
            db.rollback(); explain_actor(db,actor_id,PROVIDER_ROLES); get_school(db,actor_id,school_id)
            current=lookup(db,school_id,item_id)
            if current.version!=data.expected_version: raise DomainError('LAUNCH_VERSION_CONFLICT',409)
            validate_contract(db,school_id,current.agreement_service_id,current.due_date)
            if target in ('IN_PROGRESS','COMPLETED') and not db.scalar(select(dependencies_done(item_id))): raise DomainError('LAUNCH_DEPENDENCIES_INCOMPLETE',409)
            if target=='COMPLETED' and current.requires_evidence and not db.scalar(select(evidence_ready(current.agreement_service_id,current.evidence_task_id))): raise DomainError('LAUNCH_APPROVED_EVIDENCE_REQUIRED',409)
            raise DomainError('LAUNCH_CONDITIONS_CHANGED',409)
        audit(db,actor_id,school_id,'LAUNCH_MILESTONE_'+target,'launch_milestone',item_id,version=data.expected_version+1,note=data.note)
        result=view(db,actor_id,school_id)
    return result
