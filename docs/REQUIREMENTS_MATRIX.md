# Meridian - Requirements Traceability Matrix

## Source

- Document: BRD-002
- Title: K-12 Education & International School Partnerships
- Version: 1.0
- Status: Draft / Business Discovery

## Implementation Status

- Planned: Accepted into MVP scope
- Partial: Limited MVP implementation planned
- Deferred: Outside current implementation scope
- Implemented: Development completed
- Verified: Acceptance tests passed

## Functional Requirements

| ID | Business Requirement | BRD Priority | Meridian Implementation | Target Status |
|---|---|---|---|---|
| FR-001 | Strategic partnership offering | Must | Service catalog and partnership packages | Planned |
| FR-002 | Structured school onboarding | Must | School registration and onboarding workflow | Planned |
| FR-003 | School-specific scope and responsibility matrix | Must | Agreement and agreement service records | Planned |
| FR-004 | Annual school support package | Must | Annual agreements, fees and service calendar | Planned |
| FR-005 | School compliance calendar | Must | Compliance tasks, deadlines and ownership | Planned |
| FR-006 | Compliance renewal reminders | Must | Configurable rules and in-app notifications | Planned |
| FR-007 | Audit readiness and evidence organization | Must | Evidence upload, review and gap tracking | Planned |
| FR-008 | PTA process support | Must | Meetings, records and follow-up actions | Partial |
| FR-009 | Parent engagement and intervention | Must | Concern intake, assignment, escalation and closure | Planned |
| FR-010 | CWC-related support | Should | Pending clarification of meaning and legal scope | Deferred |
| FR-011 | Tiered service packages | Must | Configurable Core, Strategic and Platinum packages | Planned |
| FR-012 | Premium professional services | Should | Catalog entries with professional service boundaries | Partial |
| FR-013 | School launch milestones | Should | Milestone templates and readiness tracking | Planned |
| FR-014 | School-specific service requests | Should | Basic request tracking | Partial |
| FR-015 | Annual renewal readiness | Should | Delivery summary and renewal proposal | Partial |
| FR-016 | Package customization | Could | Agreement-specific service and pricing adjustments | Partial |

## Non-Functional Requirements

| ID | Category | MVP Implementation |
|---|---|---|
| NFR-001 | Usability | Consistent UI, clear statuses and validation messages |
| NFR-002 | Security and Privacy | Authentication, RBAC, school isolation and data minimization |
| NFR-003 | Compliance | Explicit responsibilities and professional service boundaries |
| NFR-004 | Availability | Health endpoint and reproducible local deployment |
| NFR-005 | Reliability | Transactions, constraints and reminder deduplication |
| NFR-006 | Scalability | Reusable service definitions, packages and templates |
| NFR-007 | Auditability | Traceable business actions and evidence history |
| NFR-008 | Performance | Pagination, indexed queries and efficient aggregations |

## Acceptance Tests

| Test ID | Requirement | Expected Result |
|---|---|---|
| AT-001 | FR-001, FR-011 | Administrator can configure a service package |
| AT-002 | FR-002, FR-013 | Agreement approval generates onboarding milestones |
| AT-003 | FR-003 | Agreement records included services and responsibilities |
| AT-004 | FR-003, FR-016 | Package changes do not modify approved agreements |
| AT-005 | FR-004 | Annual fee and renewal date are recorded |
| AT-006 | FR-005 | Overdue compliance tasks are identified correctly |
| AT-007 | FR-006 | Repeated reminder runs do not create duplicates |
| AT-008 | FR-007 | Required evidence must be approved before task completion |
| AT-009 | FR-008 | PTA follow-up actions can be assigned and completed |
| AT-010 | FR-009 | Parent concerns can be assigned, escalated and closed |
| AT-011 | FR-015 | Renewal preserves previous agreement history |
| AT-012 | NFR-002 | Unauthorized school access is rejected |
| AT-013 | NFR-005 | Failed agreement approval rolls back related changes |
| AT-014 | NFR-007 | Material business actions generate audit records |

## Validation Notes

The BRD describes business requirements rather than an approved software specification. Meridian's technical implementation is a proposal. Regulatory requirements, commercial terms, service boundaries, SLAs and KPI targets require stakeholder validation. No requirement is considered verified until its acceptance criteria have been tested.
