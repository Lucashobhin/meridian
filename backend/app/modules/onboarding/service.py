from datetime import timedelta
from sqlalchemy import select, func, insert
from app.core.domain import DomainError
from app.core.operations import transaction, lock_school, scope, failed, update_if, audit
from app.modules.agreements.models import Agreement, AgreementStatus
from app.modules.onboarding.models import Milestone, MilestoneStatus, OnboardingEvidenceLink
from app.modules.onboarding.refinement import templates, NEW_PREFIX, PORTAL, BASELINE, portal_ready, evidence_ready
from app.modules.schools.models import School, SchoolStatus
from app.modules.schools.service import PROVIDER_ROLES, school_access
from app.modules.onboarding.schemas import MilestoneResponse

# Illustrative delivery templates, not statutory requirements.
TEMPLATES = (
    ('KICKOFF', 'Partnership kickoff', 'Confirm contacts, goals and agreed responsibilities.', 3),
    ('RECORDS', 'Collect school records', 'Collect the agreed baseline information from the school.', 10),
    ('CALENDAR', 'Confirm service calendar', 'Agree applicable activities, owners and deadlines.', 17),
    ('READINESS', 'Review delivery readiness', 'Review outstanding gaps and confirm delivery readiness.', 30),
)


def generate_milestones(db, agreement):
    db.execute(insert(Milestone), [dict(agreement_id=agreement.id, code=code, title=title, description=description,
               due_date=min(agreement.start_date + timedelta(days=days), agreement.end_date), is_required=True)
               for code, title, description, days in templates(db, agreement)])


def list_milestones(db, actor_id, school_id=None, agreement_id=None):
    stmt = select(Milestone).join(Agreement).join(School).where(school_access(actor_id))
    if school_id is not None:
        stmt = stmt.where(School.id == school_id)
    if agreement_id is not None:
        stmt = stmt.where(Agreement.id == agreement_id)
    items = list(db.scalars(stmt.order_by(Milestone.due_date, Milestone.id)))
    links = dict(db.execute(select(OnboardingEvidenceLink.milestone_id, OnboardingEvidenceLink.task_id).where(
        OnboardingEvidenceLink.milestone_id.in_([m.id for m in items]))).all())
    return [MilestoneResponse.model_validate(m).model_copy(update={'evidence_task_id': links.get(m.id)}) for m in items]


def complete(db, actor_id, milestone_id, data):
    with transaction(db):
        row = db.execute(select(Milestone.agreement_id, Agreement.school_id).join(Agreement).join(School).where(Milestone.id == milestone_id, school_access(actor_id))).first()
        if not row:
            raise DomainError('MILESTONE_NOT_FOUND', 404)
        agreement_id, school_id = row
        school = lock_school(db, actor_id, school_id)
        parent = select(Agreement.id).where(Agreement.id == agreement_id, Agreement.status == AgreementStatus.APPROVED).exists()
        onboarding = select(School.id).where(School.id == school_id, School.status == SchoolStatus.ONBOARDING).exists()
        item = db.get(Milestone, milestone_id, populate_existing=True)
        code = item.code
        if item.status == MilestoneStatus.COMPLETED:
            raise DomainError('MILESTONE_ALREADY_COMPLETED', 409)
        if not code.startswith(NEW_PREFIX) and data.completion_note is None:
            raise DomainError('COMPLETION_NOTE_REQUIRED', 422)
        if code != BASELINE and data.evidence_task_id is not None:
            raise DomainError('EVIDENCE_LINK_NOT_APPLICABLE', 422)
        checks = []
        if code == PORTAL:
            checks.append(portal_ready(school_id))
        if code == BASELINE:
            checks.append(evidence_ready(agreement_id, data.evidence_task_id))
        result = update_if(db, Milestone, milestone_id, dict(status=MilestoneStatus.COMPLETED, completed_at=func.now(), completed_by=actor_id, completion_note=data.completion_note), Milestone.agreement_id == agreement_id, Milestone.status == MilestoneStatus.PENDING, parent, onboarding, scope(actor_id, school_id), Milestone.code == code, *checks)
        if result is None:
            def diagnose(item):
                if item.status == MilestoneStatus.COMPLETED:
                    raise DomainError('MILESTONE_ALREADY_COMPLETED', 409)
                if db.get(Agreement, agreement_id).status != AgreementStatus.APPROVED:
                    raise DomainError('AGREEMENT_NOT_APPROVED', 409)
                if db.get(School, school_id).status != SchoolStatus.ONBOARDING:
                    raise DomainError('SCHOOL_NOT_ONBOARDING', 409)
                if item.code == PORTAL and not db.scalar(select(portal_ready(school_id))):
                    raise DomainError('ASSIGNED_ACTIVE_SCHOOL_ADMIN_REQUIRED', 409)
                if item.code == BASELINE and not db.scalar(select(evidence_ready(agreement_id, data.evidence_task_id))):
                    raise DomainError('APPROVED_BASELINE_EVIDENCE_REQUIRED', 409)
            failed(db, actor_id, school_id, PROVIDER_ROLES, Milestone, milestone_id, 'MILESTONE', diagnose)
        if code == BASELINE:
            db.add(OnboardingEvidenceLink(milestone_id=milestone_id, task_id=data.evidence_task_id))
            audit(db, actor_id, school_id, 'MILESTONE_COMPLETED', 'milestone', milestone_id, evidence_task_id=data.evidence_task_id)
        else:
            audit(db, actor_id, school_id, 'MILESTONE_COMPLETED', 'milestone', milestone_id)
        pending = select(Milestone.id).where(Milestone.agreement_id == agreement_id, Milestone.is_required.is_(True), Milestone.status != MilestoneStatus.COMPLETED).exists()
        activated = update_if(db, School, school_id, dict(status=SchoolStatus.ACTIVE, updated_at=func.now()), School.status == SchoolStatus.ONBOARDING, parent, ~pending, school_access(actor_id, PROVIDER_ROLES))
        if activated is not None:
            audit(db, actor_id, school_id, 'SCHOOL_ACTIVATED', 'school', school_id, agreement_id=agreement_id)
        elif not db.scalar(select(pending)):
            db.rollback()
            raise DomainError('SCHOOL_ACTIVATION_STATE_CHANGED', 409)
        return MilestoneResponse.model_validate(db.get(Milestone, milestone_id, populate_existing=True)).model_copy(update={'evidence_task_id': data.evidence_task_id})
