# Meridian - Engineering Guidelines

## Core Logic Guardrails

1. Verify exact business logic in an in-memory SQLite sandbox before delivering implementation.
2. Test successful operations, invalid states, edge cases and transaction rollback.
3. Use conditional state writes that validate expected current and related states.
4. Commit state changes, generated records and audit events in the same transaction.
5. If a conditional write affects zero rows, roll back, inspect the actual state and return the appropriate specific domain error.
6. Use database constraints or locking where conditional writes alone cannot protect concurrent cross-table invariants.
7. Implement only the current feature slice.
8. Keep code simple, readable and maintainable.
9. Do not introduce unnecessary dependencies, endpoints or architectural abstractions.
10. Distinguish sandbox verification from PostgreSQL integration and concurrency tests.

## Development Cycle

Plan -> Explain -> Implement -> Test -> Review -> Commit

## Definition of Done

- Feature acceptance criteria satisfied.
- Relevant tests executed successfully.
- Known limitations documented.
- No unrelated modifications.
- Implementation understood by the developer.
