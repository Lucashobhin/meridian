# Meridian - Data Model

## Design Principles

- Use integer primary keys.
- Enforce relationships using foreign keys.
- Use enums for controlled business statuses.
- Use decimal values for monetary amounts.
- Use timezone-aware timestamps.
- Use unique constraints to prevent duplicate records.
- Preserve approved agreement history.
- Introduce tables incrementally through Alembic migrations.

## Phase 1 - Authentication

### users
- id: Integer, primary key
- full_name: String
- email: String, unique
- hashed_password: String
- role: ADMIN / MANAGER / SCHOOL_ADMIN
- is_active: Boolean
- created_at: DateTime

## Phase 2 - School Management

### schools
- id: Integer, primary key
- name: String
- city: String
- state: String
- contact_name: String
- contact_email: String
- contact_phone: String, nullable
- stage: ESTABLISHMENT / OPERATIONAL
- status: PROSPECT / QUALIFIED / ONBOARDING / ACTIVE
- created_at: DateTime
- updated_at: DateTime

### school_memberships
- id: Integer, primary key
- school_id: FK schools.id
- user_id: FK users.id
- created_at: DateTime

Unique constraint: school_id + user_id

## Phase 3 - Commercial Management

### services
- id: Integer, primary key
- name: String, unique
- description: Text
- category: String
- is_active: Boolean

### packages
- id: Integer, primary key
- name: String, unique
- description: Text
- annual_fee: Numeric(12, 2)
- is_active: Boolean

### package_services
- id: Integer, primary key
- package_id: FK packages.id
- service_id: FK services.id

Unique constraint: package_id + service_id

### agreements
- id: Integer, primary key
- school_id: FK schools.id
- package_id: FK packages.id
- previous_agreement_id: FK agreements.id, nullable
- package_name: String
- annual_fee: Numeric(12, 2)
- start_date: Date
- end_date: Date
- status: DRAFT / APPROVED / EXPIRED
- approved_by: FK users.id, nullable
- approved_at: DateTime, nullable
- created_at: DateTime

Constraints:
- annual_fee >= 0
- end_date > start_date

### agreement_services
- id: Integer, primary key
- agreement_id: FK agreements.id
- service_id: FK services.id
- service_name: String
- scope: Text
- provider_responsibility: Text
- school_responsibility: Text

Unique constraint: agreement_id + service_id

Service details are snapshots. Approved agreement records must not change when the original package or service is modified.

## Phase 4 - Onboarding

### milestones
- id: Integer, primary key
- agreement_id: FK agreements.id
- code: String
- title: String
- description: Text
- assigned_to: FK users.id, nullable
- due_date: Date
- is_required: Boolean
- status: PENDING / COMPLETED
- completed_at: DateTime, nullable

Unique constraint: agreement_id + code

## Phase 5 - Compliance

### compliance_tasks
- id: Integer, primary key
- agreement_service_id: FK agreement_services.id
- title: String
- description: Text
- assigned_to: FK users.id
- due_date: Date
- requires_evidence: Boolean
- status: PENDING / IN_PROGRESS / UNDER_REVIEW / COMPLETED
- completed_at: DateTime, nullable
- created_at: DateTime

School ownership is derived through the agreement service and its parent agreement.
Overdue is a calculated condition, not a stored status.

## Phase 6 - Evidence and Automation

### evidence
- id: Integer, primary key
- task_id: FK compliance_tasks.id
- uploaded_by: FK users.id
- original_filename: String
- storage_key: String, unique
- content_type: String
- size_bytes: Integer
- status: PENDING / APPROVED / REJECTED
- reviewed_by: FK users.id, nullable
- review_reason: Text, nullable
- reviewed_at: DateTime, nullable
- created_at: DateTime

### reminder_rules
- id: Integer, primary key
- days_before_due: Integer, unique
- is_active: Boolean

Negative values represent overdue reminders.

### notifications
- id: Integer, primary key
- user_id: FK users.id
- task_id: FK compliance_tasks.id
- rule_id: FK reminder_rules.id
- task_due_date: Date
- message: String
- is_read: Boolean
- created_at: DateTime

Unique constraint: user_id + task_id + rule_id + task_due_date

### audit_logs
- id: Integer, primary key
- actor_id: FK users.id, nullable
- school_id: FK schools.id, nullable
- action: String
- entity_type: String
- entity_id: Integer
- details: JSON
- created_at: DateTime

A null actor represents a system-generated action.

## Phase 7 - Additional Services

- parent_cases
- pta_meetings
- pta_actions
- renewal_reviews

Detailed schemas will be finalized when these features enter implementation.

## Notes

This is a proposed logical data model. Exact column lengths, indexes, deletion policies and concurrency constraints will be finalized during the relevant implementation phase. All demonstration records must be synthetic.
