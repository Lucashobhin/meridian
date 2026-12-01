# Meridian — Slice 2: Business Operations

## Install (Windows PowerShell)

Run from the existing `backend` directory. Stop Uvicorn first. Ensure Docker
PostgreSQL is running and `.env` points to the intended development database.
The installer uses the existing `.venv\Scripts\python.exe`.

```powershell
$dest = Join-Path $env:TEMP ("meridian-slice2-" + [guid]::NewGuid()); Expand-Archive -Path "$HOME\Downloads\meridian-slice-2-operations.zip" -DestinationPath $dest; powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$dest\setup.ps1" -BackendPath (Get-Location).Path -SeedDemo
```

`-SeedDemo` explicitly opts in to synthetic records and prompts for a demo-only
password (12–128 characters). Omit that switch to install without demo accounts.
Later you can run `python seed_demo.py` separately. Existing account passwords
are not reset. Seed operations commit per service call; if interrupted, rerun
reuses existing named records and does not delete anything. It is not a database
reset, and should never run on production data.

```powershell
python -m uvicorn app.main:app --reload --port 8002
```

Swagger: http://127.0.0.1:8002/docs

Demo accounts: `meridian.demo.admin@example.com`,
`meridian.demo.manager@example.com`, `meridian.demo.school@example.com`.
All use the password entered at first seed; existing accounts retain their passwords.

## Routes (Bearer token required)

| Method | Path | Access / request body |
|---|---|---|
| GET | /agreements | All roles, scoped; optional school_id |
| GET | /agreements/{id} | All roles, scoped |
| POST | /agreements | Admin or assigned manager; school_id, package_id, start_date, end_date; optional renewal_date, annual_fee, support_limits, exclusions |
| POST | /agreements/{id}/approve | Admin only; no body |
| GET | /milestones | All scoped; optional school_id, agreement_id |
| POST | /milestones/{id}/complete | Scoped provider; completion_note |
| GET | /compliance/tasks | All scoped; school_id, status, due_from, due_to, overdue filters |
| POST | /compliance/tasks | Scoped provider; agreement_service_id, title, description, assigned_to, due_date, requires_evidence |
| PATCH | /compliance/tasks/{id} | Scoped provider; status IN_PROGRESS or COMPLETED (only non-evidence tasks may complete directly) |
| GET | /evidence | All scoped; optional task_id, school_id, status |
| POST | /compliance/tasks/{id}/evidence | All scoped; original_filename, content_type, content_base64 |
| POST | /evidence/{id}/review | Scoped provider; status APPROVED or REJECTED, review_reason required on rejection |
| GET | /evidence/{id}/download | All scoped; protected attachment |
| GET | /parent-cases | All scoped; optional school_id, status |
| POST | /parent-cases | All scoped; school_id, title, description, priority |
| POST | /parent-cases/{id}/assign | Scoped provider; assigned_to (active scoped provider) |
| POST | /parent-cases/{id}/escalate | Scoped provider; reason |
| PATCH | /parent-cases/{id} | Scoped provider; status IN_PROGRESS, RESOLVED, CLOSED; resolution required only on RESOLVED |
| GET | /pta/meetings | All scoped; optional school_id |
| POST | /pta/meetings | All scoped; school_id, title, meeting_date, notes |
| GET | /pta/meetings/{id}/actions | All scoped |
| POST | /pta/meetings/{id}/actions | All scoped; title, assigned_to, due_date |
| POST | /pta/actions/{id}/complete | Scoped provider or assigned school admin |
| GET | /dashboard/summary | All scoped; days=30 by default, range 1–90 |

All existing Slice 1 endpoints remain. For scoped assignment lookups, admins can
use existing `/schools/assignees` and `/schools/{id}/memberships`; managers may
assign themselves. IDs are returned by the API; never assume fixed IDs.

## Idempotency

Optional `Idempotency-Key` header (1–128 printable non-space ASCII characters) on
POST /schools, POST /agreements, POST /agreements/{id}/approve. Scope is actor +
concrete method/route + key. Reusing the same key with the same normalized
request returns the original successful response and status. Reusing with a
different normalized payload returns `409 IDEMPOTENCY_KEY_REUSED`. Failed
requests do not consume the key. Current account role and school access are
checked before replay. Use a new key for a new intended operation. Replay is
not a fresh read of the resource; use GET for current state. Keys have no expiry
in this prototype.

## States and safety

- Schools: PROSPECT -> QUALIFIED -> ONBOARDING -> ACTIVE. The last transition
  happens when all four required milestones are completed. School stage
  (ESTABLISHMENT/OPERATIONAL) is independent of partnership status.
- Agreements: DRAFT -> APPROVED only. Package fee, pricing basis, support limits,
  exclusions and service responsibility snapshots are captured at creation.
  No edit/delete endpoint exists. Approval does not read mutable catalog terms.
  New drafts only for qualified schools; actual renewal/recontracting deferred.
- Compliance: PENDING -> IN_PROGRESS -> UNDER_REVIEW -> COMPLETED. Rejection
  sends the task back to IN_PROGRESS, preserving rejected evidence. Tasks with
  no required evidence may complete directly. One submitted document at a time
  is the MVP evidence rule. Task due date must be within agreement dates.
- Parent: OPEN -> ASSIGNED -> IN_PROGRESS -> RESOLVED -> CLOSED. Escalation
  raises priority independently; resolution must precede closure.
- PTA: meeting record and follow-up action, scoped assignee, due date, completion.
- User and school row locks serialize related writes on PostgreSQL. Conditional
  SQL rechecks states and authorization; state changes, generated records,
  audit events and idempotency success records commit together.

Evidence uses bounded base64 JSON (up to 2 MiB decoded) and database binary
storage to avoid filesystem/DB split transactions. Downloads require school
scope and use attachment/octet-stream. File MIME is declared, not scanned or
verified; use synthetic files only. A production implementation requires
request-size limits, malware scanning, storage/retention/consent policies.

Dashboard uses SQL aggregates and deadline filters; days_remaining is calculated
from the server's local date. Annual contract value sums approved agreements
whose term covers that date, not revenue. Compliance completion rate is null
when no tasks exist. Open cases exclude RESOLVED and CLOSED. Alert list is
bounded to 50 records, includes overdue non-renewal activities, and shows
renewals due from today to the selected cutoff. Alerts are query-time visibility,
not delivered notifications. Multi-query dashboard may reflect concurrent
commits under PostgreSQL READ COMMITTED.

## Verification

```powershell
python -m pytest -q tests/test_slice2_smoke.py
```

Two workflow smoke groups use a real Alembic-migrated in-memory SQLite DB with
foreign keys enabled. Existing Slice 1 regression fixture is updated to migrate
head; no test assertions about business behavior were removed. Run all SQLite
regressions if desired:

```powershell
python -m pytest -q tests/test_auth_phase_13.py tests/test_rbac_phase_14.py tests/test_auth_review_phase_15.py tests/test_slice1_smoke.py tests/test_slice2_smoke.py
```

PostgreSQL integration and concurrent requests must still be verified locally.
The PowerShell installer itself is not executable in the Linux sandbox.

## MVP boundaries

No live statutory requirements, real parent/student data, renewal execution,
background reminders, legal/tax advice, payment integration, catalog updates,
public parent portal, file malware scanning, or audit read API. Existing auth
user-creation audit logging is still outstanding. Agreement snapshots are
immutable through the application API, not protected from privileged direct SQL.
Demo dates, service scopes and prices are illustrative, not approved policies.
