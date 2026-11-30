
# Business and Technical Assumptions

## Business Assumptions

| ID | Assumption | Status |
|---|---|---|
| A-001 | Meridian is primarily an internal service management platform. | Pending validation |
| A-002 | School representatives receive restricted access. | Pending validation |
| A-003 | Service packages and fees are configurable. | Proposed |
| A-004 | Compliance requirements vary by school and jurisdiction. | Pending validation |
| A-005 | Reminders are delivered through in-app notifications for the MVP. | Proposed |
| A-006 | CWC-specific functionality is deferred until its scope is clarified. | Pending clarification |

## Technical Decisions

- Modular monolith architecture.
- PostgreSQL as the primary database.
- REST-based frontend and backend communication.
- Role-based and school-level authorization.
- Synthetic data for development and demonstration.
- No external statutory or payment integrations.

## Limitations

Meridian does not guarantee statutory approvals
or independently provide regulated legal or tax advice.

The MVP demonstrates proposed workflows and does
not represent a validated regulatory compliance system.
