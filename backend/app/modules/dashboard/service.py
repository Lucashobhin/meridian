from datetime import date, timedelta
from decimal import Decimal
from sqlalchemy import select, func
from app.modules.schools.models import School, SchoolStatus
from app.modules.schools.service import school_access
from app.modules.agreements.models import Agreement, AgreementService, AgreementStatus
from app.modules.onboarding.models import Milestone, MilestoneStatus
from app.modules.compliance.models import ComplianceTask, Evidence, TaskStatus, EvidenceStatus
from app.modules.engagement.models import ParentCase, CaseStatus, PTAMeeting, PTAAction
from app.modules.dashboard.schemas import DashboardSummary, DeadlineAlert


def summary(db, actor_id, days=30):
    today = date.today()
    cutoff = today + timedelta(days=days)
    visible = select(School.id).where(school_access(actor_id))
    school_scope = School.id.in_(visible)
    counts = {state.value: 0 for state in SchoolStatus}
    counts.update({state.value: n for state, n in db.execute(select(School.status, func.count()).where(school_scope).group_by(School.status))})
    agreement_base = select(Agreement).join(School).where(school_scope, Agreement.status == AgreementStatus.APPROVED)
    active = agreement_base.where(Agreement.start_date <= today, Agreement.end_date >= today).subquery()
    active_count, value = db.execute(select(func.count(), func.coalesce(func.sum(active.c.annual_fee), 0)).select_from(active)).one()
    task_base = select(ComplianceTask).join(AgreementService).join(Agreement).join(School).where(school_scope, Agreement.status == AgreementStatus.APPROVED)
    task_sub = task_base.subquery()
    def count(query):
        return db.scalar(select(func.count()).select_from(query.subquery()))
    total = count(task_base)
    completed = count(task_base.where(ComplianceTask.status == TaskStatus.COMPLETED))
    pending_tasks = task_base.where(ComplianceTask.status != TaskStatus.COMPLETED)
    overdue = count(pending_tasks.where(ComplianceTask.due_date < today))
    upcoming = count(pending_tasks.where(ComplianceTask.due_date >= today, ComplianceTask.due_date <= cutoff))
    pending_evidence = db.scalar(select(func.count()).select_from(Evidence).join(task_sub, Evidence.task_id == task_sub.c.id).where(Evidence.status == EvidenceStatus.PENDING))
    cases = select(ParentCase).join(School).where(school_scope, ParentCase.status.not_in((CaseStatus.RESOLVED, CaseStatus.CLOSED)))
    milestones = select(Milestone).join(Agreement).join(School).where(school_scope, Agreement.status == AgreementStatus.APPROVED, Milestone.status == MilestoneStatus.PENDING)
    actions = select(PTAAction).join(PTAMeeting).join(School).where(school_scope, PTAAction.completed.is_(False))
    renewals = agreement_base.where(Agreement.renewal_date >= today, Agreement.renewal_date <= cutoff)
    alerts = []
    # SQL filters and ordering determine due records. No stored or scheduled notifications.
    queries = [
        ('COMPLIANCE', pending_tasks, ComplianceTask.id, ComplianceTask.title, ComplianceTask.due_date),
        ('MILESTONE', milestones, Milestone.id, Milestone.title, Milestone.due_date),
        ('PTA_ACTION', actions, PTAAction.id, PTAAction.title, PTAAction.due_date),
        ('RENEWAL', renewals, Agreement.id, Agreement.package_name, Agreement.renewal_date),
    ]
    for kind, base, entity_id, title, due in queries:
        stmt = base.with_only_columns(entity_id, School.id, School.name, title, due, maintain_column_froms=True).where(due <= cutoff).order_by(due, entity_id).limit(30)
        for ident, sid, name, label, deadline in db.execute(stmt):
            alerts.append(DeadlineAlert(type=kind, id=ident, school_id=sid, school_name=name, title=label, due_date=deadline, days_remaining=(deadline - today).days))
    alerts.sort(key=lambda a: (a.due_date, a.type, a.id))
    return DashboardSummary(as_of=today, alert_window_days=days, total_schools=sum(counts.values()), schools_by_status=counts,
            active_agreements=active_count, annual_contract_value=Decimal(value), compliance_total=total, compliance_completed=completed,
            compliance_completion_rate=round(completed * 100 / total, 1) if total else None, overdue_compliance=overdue,
            upcoming_compliance=upcoming, pending_evidence=pending_evidence, open_parent_cases=count(cases), escalated_parent_cases=count(cases.where(ParentCase.escalated.is_(True))),
            pending_milestones=count(milestones), pending_pta_actions=count(actions), upcoming_renewals=count(renewals), alerts=alerts[:50])
