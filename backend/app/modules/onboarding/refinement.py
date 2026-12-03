"""Versioned onboarding templates and completion predicates, only for new approvals."""
from sqlalchemy import select, func
from app.modules.agreements.models import AgreementService
from app.modules.auth.models import Role, User
from app.modules.compliance.models import ComplianceTask, Evidence, TaskStatus, EvidenceStatus
from app.modules.schools.models import School, SchoolStage, SchoolMembership

NEW_PREFIX = 'V2_NEW_'
PORTAL = 'V2_OP_PORTAL'
BASELINE = 'V2_OP_BASELINE'


def templates(db, agreement):
    stage = db.scalar(select(School.stage).where(School.id == agreement.school_id))
    if stage == SchoolStage.ESTABLISHMENT:
        has_guidance = db.scalar(select(select(AgreementService.id).where(
            AgreementService.agreement_id == agreement.id,
            func.lower(func.trim(AgreementService.service_name)).in_(
                ('establishment guidance', 'demo | establishment guidance'))).exists()))
        planning = ('V2_NEW_ROADMAP', 'Prepare establishment roadmap',
                    'Define initial launch checkpoints, owners and dependencies; the roadmap need not be completed.', 17) if has_guidance else (
                    'V2_NEW_PLAN', 'Prepare contracted service plan', 'Agree initial activities, owners and deadlines for contracted services only.', 17)
        return (
            ('V2_NEW_KICKOFF', 'Conduct partnership kickoff', 'Confirm promoter objectives, contacts and contractual responsibilities.', 3),
            ('V2_NEW_PORTAL', 'Establish school portal access', 'Invite or assign the authorized school representative and confirm access.', 10),
            planning,
            ('V2_NEW_READY', 'Confirm service delivery readiness', 'Review the agreed plan and confirm the partnership can begin delivery.', 30),
        )
    has_compliance = db.scalar(select(select(AgreementService.id).where(
        AgreementService.agreement_id == agreement.id,
        func.lower(func.trim(AgreementService.service_name)).in_(('compliance coordination', 'demo | compliance coordination'))).exists()))
    calendar = ('V2_OP_CALENDAR', 'Prepare initial compliance calendar', 'Agree applicable obligations, deadlines and responsible owners.', 21) if has_compliance else (
        'V2_OP_CALENDAR', 'Prepare initial service activity plan', 'Agree initial activities, deadlines and owners for contracted services only.', 21)
    return (
        ('V2_OP_DISCOVERY', 'Conduct institutional discovery review', 'Review existing operations, challenges and service expectations with school management.', 3),
        (PORTAL, 'Establish school portal access', 'Confirm an active School Admin account is assigned to this school.', 7),
        (BASELINE, 'Review baseline institutional documents', 'Review agreed institutional records; link an approved evidence request from this agreement.', 14),
        calendar,
        ('V2_OP_READY', 'Confirm annual service delivery plan', 'Agree initial priorities and confirm readiness to deliver contracted services.', 30),
    )


def portal_ready(school_id):
    return select(SchoolMembership.id).join(User, User.id == SchoolMembership.user_id).where(
        SchoolMembership.school_id == school_id, User.role == Role.SCHOOL_ADMIN,
        User.is_active.is_(True)).exists()


def evidence_ready(agreement_id, task_id):
    return select(ComplianceTask.id).join(AgreementService, AgreementService.id == ComplianceTask.agreement_service_id).where(
        ComplianceTask.id == task_id, AgreementService.agreement_id == agreement_id,
        ComplianceTask.requires_evidence.is_(True), ComplianceTask.status == TaskStatus.COMPLETED,
        select(Evidence.id).where(Evidence.task_id == ComplianceTask.id, Evidence.status == EvidenceStatus.APPROVED).exists()).exists()
