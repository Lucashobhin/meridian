# Meridian - Business Rules

## 1. Authorization

- BR-001: Administrators can access all schools.
- BR-002: Managers can access assigned schools only.
- BR-003: School administrators can access their own school.
- BR-004: Authorization must be enforced by the backend.

## 2. School Management

- BR-005: School stage is either ESTABLISHMENT or OPERATIONAL.
- BR-006: Partnership status is independent of school stage.
- BR-007: An approved agreement is required before onboarding.
- BR-008: Required onboarding milestones must be completed before activating a partnership.

## 3. Services and Packages

- BR-009: A package contains one or more services.
- BR-010: Service definitions and package fees are configurable.
- BR-011: Inactive services cannot be added to new agreements.

## 4. Agreements

- BR-012: Agreement fees cannot be negative.
- BR-013: Agreement end date must follow its start date.
- BR-014: Only administrators can approve agreements.
- BR-015: Approved agreements preserve contracted services, responsibilities and pricing.
- BR-016: Package changes must not affect approved agreements.
- BR-017: Agreement approval and onboarding generation must occur within one database transaction.
- BR-018: Repeated approval must not generate duplicate tasks.
- BR-019: Renewal creates a new agreement.

## 5. Compliance

- BR-020: Each compliance task belongs to a school.
- BR-021: Each task has a responsible party and deadline.
- BR-022: Tasks requiring evidence cannot be completed without approved evidence.
- BR-023: Overdue status is calculated from the due date and completion status.
- BR-024: Rejected evidence requires a reason.

## 6. Notifications

- BR-025: Reminders are generated for incomplete tasks.
- BR-026: Duplicate reminders must be prevented.
- BR-027: Completed tasks must not generate new reminders.

## 7. Parent Engagement

- BR-028: Parent concerns belong to a specific school.
- BR-029: Each concern has a status and priority.
- BR-030: Closing a concern requires a resolution summary.

## 8. Audit Trail

- BR-031: Material business actions must record the actor, action, affected entity and timestamp.
- BR-032: Audit records cannot be modified through normal APIs.

## 9. Commercial and Regulatory Boundaries

- Fees are configurable and subject to business approval.
- Regulatory activities require jurisdiction-specific validation.
- Meridian does not guarantee statutory approvals.
- Legal and tax services require qualified professionals.

## Status

These rules are proposed MVP implementation decisions. They require stakeholder validation before production use.
