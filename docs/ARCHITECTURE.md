# Meridian - System Architecture

## Architecture Style

Modular monolith with a REST API.

## Technology Stack

Frontend:
- React
- TypeScript
- Vite
- Tailwind CSS

Backend:
- FastAPI
- SQLAlchemy 2.0
- Pydantic
- Alembic

Database:
- PostgreSQL

Infrastructure:
- Docker Compose
- GitHub Actions

## Backend Structure

app/
  core/
  modules/
    auth/
    schools/
    catalog/
    agreements/
    onboarding/
    compliance/
    engagement/
    audit/
    jobs/
  main.py

## Layer Responsibilities

- Routers handle HTTP communication.
- Schemas validate input and output.
- Services implement business logic.
- Models define persistent data.
- Core contains shared infrastructure.

## Transaction Management

Business operations that modify multiple records must execute within a single transaction.
Service functions own business transaction boundaries.
Generated records and audit events are committed together with the associated state change.
Conditional writes must validate expected states.
Cross-table concurrency invariants may require PostgreSQL row locking or database constraints.

## Security

- Password hashing.
- JWT authentication.
- Role-based authorization.
- School-level access checks.
- Restricted evidence file access.
- Environment-based secret configuration.

## Testing

- Unit and integration tests using Pytest.
- SQLite sandbox verification for business logic.
- PostgreSQL integration and concurrency verification.
- Automated frontend build validation.

## Design Constraints

- No microservices.
- No unnecessary abstraction layers.
- No external integrations in the core MVP.
- No hardcoded regulatory requirements.
- Implement only the current feature slice.
