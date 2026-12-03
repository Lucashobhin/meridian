"""Explicit, rerunnable synthetic demo seeding. Never use in production.

Creates separate demo accounts; never resets existing passwords or records.
Existing named records are reused. No real student or parent information.
"""
import base64
from datetime import date, timedelta
from getpass import getpass
from sqlalchemy import select
from app.core.database import SessionLocal
from app.core.idempotency import execute
from app.modules.auth import service as auth
from app.modules.auth.models import Role, User
from app.modules.auth.schemas import AdminCreate, UserCreate
from app.modules.schools import service as schools
from app.modules.schools.models import School, SchoolStatus, SchoolMembership
from app.modules.schools.schemas import SchoolCreate
from app.modules.catalog import service as catalog
from app.modules.catalog.models import Service, Package
from app.modules.catalog.schemas import ServiceCreate, PackageCreate
from app.modules.agreements import service as agreements
from app.modules.agreements.models import Agreement, AgreementStatus
from app.modules.agreements.schemas import AgreementCreate
from app.modules.onboarding import service as onboarding
from app.modules.onboarding.models import MilestoneStatus
from app.modules.onboarding.schemas import MilestoneComplete
from app.modules.compliance import service as compliance
from app.modules.compliance.models import ComplianceTask
from app.modules.compliance.schemas import TaskCreate, TaskUpdate, EvidenceCreate, EvidenceReview
from app.modules.engagement import service as engagement
from app.modules.engagement.models import ParentCase, PTAMeeting, PTAAction
from app.modules.engagement.schemas import CaseCreate, CaseAssign, CaseTransition, CaseEscalate, MeetingCreate, ActionCreate

DEMO_USERS = (
    ('Meridian Demo Administrator', 'meridian.demo.admin@example.com', Role.ADMIN),
    ('Meridian Demo Manager', 'meridian.demo.manager@example.com', Role.MANAGER),
    ('Meridian Demo School Admin', 'meridian.demo.school@example.com', Role.SCHOOL_ADMIN),
)

SERVICES = (
    ('Establishment Guidance', 'Establishment', 'Coordinate agreed establishment milestones and readiness.', 'Review readiness and coordinate guidance.', 'Provide institutional records and own statutory submissions.'),
    ('Compliance Coordination', 'Compliance', 'Track agreed obligations and review supporting records.', 'Maintain the calendar and flag missing evidence.', 'Supply valid records and complete applicable obligations.'),
    ('Audit Readiness', 'Audit', 'Organize supporting records and identify gaps.', 'Review evidence completeness and communicate gaps.', 'Maintain original records and correct gaps.'),
    ('Parent Engagement', 'Engagement', 'Support concern intake and follow-up coordination.', 'Coordinate assigned cases and escalations.', 'Lead school decisions and communicate with parents.'),
    ('PTA Support', 'Engagement', 'Coordinate meeting records and action tracking.', 'Maintain agreed action tracker.', 'Conduct meetings and deliver follow-up actions.'),
    ('Specialist Referral', 'Professional', 'Coordinate referral to appropriately qualified providers.', 'Facilitate referrals only.', 'Engage qualified advisors and approve advice separately.'),
)


def seed(password, sessions=SessionLocal):
    today = date.today()
    with sessions() as db:
        user_ids = []
        for name, email, role in DEMO_USERS:
            existing = db.scalar(select(User).where(User.email == email))
            if existing:
                if existing.role != role or not existing.is_active:
                    raise RuntimeError(f'Demo account role or activation differs: {email}. No reset performed.')
                user_ids.append(existing.id)
                continue
            if role == Role.ADMIN:
                user = auth.create_admin(db, AdminCreate(full_name=name, email=email, password=password))
            else:
                user = auth.create_user(db, user_ids[0], UserCreate(full_name=name, email=email, password=password, role=role))
            user_ids.append(user.id)
        admin, manager, school_admin = user_ids
        service_ids = {}
        for name, category, description, provider, school in SERVICES:
            label = 'Demo | ' + name
            obj = db.scalar(select(Service).where(Service.name == label))
            if obj is None:
                obj = catalog.create_service(db, admin, ServiceCreate(name=label, category=category, description=description,
                    provider_responsibility=provider, school_responsibility=school,
                    exclusions='No statutory approval guarantee or unqualified professional advice.'))
            service_ids[name] = obj.id
        package_ids = {}
        definitions = (
            ('Core', '700000', ('Compliance Coordination', 'Audit Readiness', 'Parent Engagement', 'PTA Support'), 'Monthly coordination and agreed review activities.'),
            ('Strategic Partnership', '1000000', ('Establishment Guidance', 'Compliance Coordination', 'Audit Readiness', 'Parent Engagement', 'PTA Support'), 'Agreed milestone reviews and monthly delivery reviews.'),
            ('Platinum', '1250000', tuple(service_ids), 'Illustrative enhanced coordination; specialist fees separately agreed.'),
        )
        for label, fee, names, limits in definitions:
            name = 'Demo | ' + label
            obj = db.scalar(select(Package).where(Package.name == name))
            if obj is None:
                obj = catalog.create_package(db, admin, PackageCreate(name=name, description='Illustrative demo-only service package.', annual_fee=fee, service_ids=[service_ids[n] for n in names], support_limits=limits, exclusions='No approval guarantee; third-party fees excluded.'))
            package_ids[label] = obj.id
        # name, stage, city, package, age of agreement, intended state
        plans = (
            ('Greenfield International', 'OPERATIONAL', 'Bengaluru', 'Core', 340, 'ACTIVE'),
            ('Horizon Academy', 'ESTABLISHMENT', 'Mysuru', 'Strategic Partnership', 12, 'ONBOARDING'),
            ('Oakwood Public School', 'OPERATIONAL', 'Kochi', 'Platinum', 120, 'ACTIVE'),
            ('Cedar Valley School', 'ESTABLISHMENT', 'Bengaluru', 'Strategic Partnership', 0, 'QUALIFIED'),
            ('Riverstone Academy', 'ESTABLISHMENT', 'Kannur', None, 0, 'PROSPECT'),
        )
        for index, (name, stage, city, package, age, intended) in enumerate(plans):
            full_name = 'Demo | ' + name
            matches = list(db.scalars(select(School).where(School.name == full_name)))
            if len(matches) > 1:
                raise RuntimeError(f'Ambiguous demo school: {full_name}')
            if matches:
                school = matches[0]
            else:
                school = schools.create_school(db, admin, SchoolCreate(name=full_name, city=city, state='Kerala' if city in ('Kochi', 'Kannur') else 'Karnataka', contact_name='Synthetic school contact', contact_email=f'meridian.demo.contact{index}@example.com', stage=stage))
            sid = school.id
            for uid in ([manager, school_admin] if index == 0 else [manager] if index == 1 else []):
                if db.scalar(select(SchoolMembership.id).where(SchoolMembership.school_id == sid, SchoolMembership.user_id == uid)) is None:
                    schools.assign_member(db, admin, sid, uid)
            if intended == 'PROSPECT':
                continue
            if db.get(School, sid, populate_existing=True).status == SchoolStatus.PROSPECT:
                schools.qualify_school(db, admin, sid)
            existing = db.scalar(select(Agreement).where(Agreement.school_id == sid).order_by(Agreement.id).limit(1))
            if existing is None:
                start = today - timedelta(days=age)
                data = AgreementCreate(school_id=sid, package_id=package_ids[package], start_date=start, end_date=start+timedelta(days=365), renewal_date=start+timedelta(days=350))
                result = execute(db, admin, (Role.ADMIN, Role.MANAGER), 'POST /agreements', f'demo-agreement-{sid}', data.model_dump(mode='json'), lambda: agreements.create_agreement(db, admin, data), lambda a: a.school_id)
                aid = result['id']
            else:
                aid = existing.id
            if intended == 'QUALIFIED':
                continue
            if db.get(Agreement, aid, populate_existing=True).status == AgreementStatus.DRAFT:
                execute(db, admin, (Role.ADMIN,), f'POST /agreements/{aid}/approve', f'demo-approve-{aid}', {}, lambda: agreements.approve_agreement(db, admin, aid), lambda a: a.school_id)
            agreement = agreements.get_agreement(db, admin, aid)
            service = next(s for s in agreement.services if s.category == 'Compliance')
            # Clamp dates to the approved term. Relative dates make the demo useful today.
            for title, delta, evidence_required, state in (
                ('Baseline document review', -8, True, 'completed'),
                ('Review calendar and renewals', 5, False, 'pending'),
                ('Confirm supporting records', -2, True, 'overdue'),
                ('Review submitted readiness note', 9, True, 'review'),
            ):
                existing_task = db.scalar(select(ComplianceTask.id).where(ComplianceTask.agreement_service_id == service.id, ComplianceTask.title == title))
                if existing_task is not None:
                    continue
                owner = school_admin if index == 0 else manager if index == 1 else admin
                due = max(agreement.start_date, min(agreement.end_date, today+timedelta(days=delta)))
                task = compliance.create_task(db, admin, TaskCreate(agreement_service_id=service.id, title=title, description='Illustrative agreed obligation; not a validated statutory requirement.', assigned_to=owner, due_date=due, requires_evidence=evidence_required))
                if state in ('completed', 'review'):
                    note = EvidenceCreate(original_filename='demo-readiness-note.txt', content_type='text/plain', content_base64=base64.b64encode(b'Synthetic demo evidence: agreed records reviewed. No real school or student data.').decode())
                    evidence = compliance.submit_evidence(db, owner, task.id, note)
                    if state == 'completed':
                        compliance.review_evidence(db, admin, evidence.id, EvidenceReview(status='APPROVED'))
            # Complete synthetic checklist only after the seed evidence exists.
            milestones = onboarding.list_milestones(db, admin, agreement_id=aid)
            desired = milestones if intended == 'ACTIVE' else milestones[:2]
            for m in desired:
                if m.status != MilestoneStatus.PENDING:
                    continue
                kwargs = {'completion_note': 'Synthetic demo: milestone review completed.'}
                if m.code == 'V2_OP_PORTAL':
                    assigned = db.scalar(select(User.id).join(SchoolMembership, SchoolMembership.user_id == User.id).where(
                        SchoolMembership.school_id == sid, User.role == Role.SCHOOL_ADMIN, User.is_active.is_(True)).limit(1))
                    if assigned is None:
                        email = f'meridian.demo.school{index}@example.com'
                        account = db.scalar(select(User).where(User.email == email))
                        if account is None:
                            account = auth.create_user(db, admin, UserCreate(full_name=f'Synthetic {name} representative', email=email, password=password, role=Role.SCHOOL_ADMIN))
                        if account.role != Role.SCHOOL_ADMIN or not account.is_active:
                            raise RuntimeError(f'Demo school account unavailable: {email}')
                        schools.assign_member(db, admin, sid, account.id)
                if m.code == 'V2_OP_BASELINE':
                    kwargs['evidence_task_id'] = db.scalar(select(ComplianceTask.id).where(
                        ComplianceTask.agreement_service_id == service.id, ComplianceTask.title == 'Baseline document review'))
                onboarding.complete(db, admin, m.id, MilestoneComplete(**kwargs))
            if index == 0:
                case_specs = [('Communication follow-up', 'MEDIUM', 'open'), ('Transport information concern', 'HIGH', 'escalated'), ('Meeting feedback follow-up', 'LOW', 'closed')]
                for title, priority, state in case_specs:
                    if db.scalar(select(ParentCase.id).where(ParentCase.school_id == sid, ParentCase.title == title)) is not None:
                        continue
                    case = engagement.create_case(db, school_admin, CaseCreate(school_id=sid,title=title,description='Synthetic parent concern for prototype demonstration.',priority=priority))
                    if state != 'open':
                        engagement.assign_case(db, admin, case.id, CaseAssign(assigned_to=manager))
                        engagement.change_case(db, manager, case.id, CaseTransition(status='IN_PROGRESS'))
                    if state == 'escalated':
                        engagement.escalate_case(db, manager, case.id, CaseEscalate(reason='Requires additional coordination with school leadership.'))
                    if state == 'closed':
                        engagement.change_case(db, manager, case.id, CaseTransition(status='RESOLVED',resolution='Synthetic follow-up completed and next steps communicated.'))
                        engagement.change_case(db, admin, case.id, CaseTransition(status='CLOSED'))
                meeting = db.scalar(select(PTAMeeting).where(PTAMeeting.school_id == sid, PTAMeeting.title == 'Demo quarterly PTA review'))
                if meeting is None:
                    meeting = engagement.create_meeting(db, school_admin, MeetingCreate(school_id=sid,title='Demo quarterly PTA review',meeting_date=today-timedelta(days=2),notes='Synthetic meeting: discussed parent communication and follow-up responsibilities.'))
                mid = meeting.id
                if db.scalar(select(PTAAction.id).where(PTAAction.meeting_id == mid, PTAAction.title == 'Share meeting follow-up')) is None:
                    engagement.create_action(db, manager, mid, ActionCreate(title='Share meeting follow-up',assigned_to=school_admin,due_date=max(meeting.meeting_date,today+timedelta(days=7))))
        return user_ids


if __name__ == '__main__':
    print('LOCAL DEMO ONLY: creates separate synthetic accounts and records. Existing passwords are not reset.')
    password = getpass('New demo accounts password (12-128 characters; use a demo-only password): ')
    if password != getpass('Confirm password: ') or not 12 <= len(password) <= 128:
        raise SystemExit('Password mismatch or invalid length.')
    seed(password)
    print('Demo seed complete. Accounts (existing accounts keep their original password):')
    for _, email, role in DEMO_USERS:
        print(f'{role.value}: {email}')
