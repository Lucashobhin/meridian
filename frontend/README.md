# Meridian frontend — Slice 3

A React + TypeScript workspace for the existing Meridian Slice 1/2 API. All data and mutations use the REST API; no mock mode, generated demo credentials, or hardcoded operational metrics are shipped.

## Start (Windows PowerShell)

From `meridian/backend`, restart the existing backend after installing Slice 3:

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload --port 8002
```

In a second PowerShell terminal at `meridian/frontend`:

```powershell
npm.cmd run dev
```

Open `http://127.0.0.1:5173`. The default API URL is `http://127.0.0.1:8002`. To override it, copy `.env.example` to `.env` and change `VITE_API_URL`. Restart Vite after editing environment variables. No API secret goes in frontend environment files.

The installer performs `npm install` (or `npm ci` once a lockfile exists) and `npm run build`. Commit the generated `package-lock.json` for reproducibility. The CORS patch allows only localhost/127.0.0.1 development and preview ports (5173/4173), and explicitly permits Authorization, Content-Type and Idempotency-Key. It does not enable cookies or wildcard origins. Use a trusted HTTPS deployment configuration before production.

## Demo

Use the existing seeded `meridian.demo.admin@example.com`, `meridian.demo.manager@example.com`, and `meridian.demo.school@example.com` accounts with the password you entered during Slice 2 setup. Seed names have the `Demo | ` prefix. If you have already performed the approval workflow, select another qualified school and draft agreement instead. The seed is not a reset.

1. Admin: Overview → Agreements → Cedar Valley draft → View terms → Approve. Inspect the school and its four milestones under Schools & onboarding; complete them with a note. Return to Overview to verify the updated state.
2. School admin: Compliance & evidence → Greenfield's `Confirm supporting records` pending task → Submit evidence (synthetic PDF, PNG, JPEG or TXT, up to 2 MiB). Manager: same task → reject with a reason or approve corrected evidence. Try a protected download. Parent intervention → log/assign/escalate/resolve/close; PTA tracker → record meeting/add/complete follow-up.

Role restrictions come from the existing API. The frontend hides unauthorized actions for usability, not as an authorization boundary. Managers and school administrators can select themselves for assignment; admins have access to the scoped membership directory. Where the backend does not expose a user directory, existing assignees appear by ID. Account creation remains in Postman/Swagger. Agreements and catalog entries cannot be edited/deleted because the backend does not offer those endpoints. PTA deadline alerts link to a school-filtered meeting list (the alert does not include meeting ID). No background notifications, renewal execution, billing or audit-history UI.

## Architecture

- `src/api.ts`: typed API client, bearer token, error translation, protected file download.
- `src/types.ts`: API response contracts.
- `src/ui.tsx`: reusable panels, forms, modal mutation workflow, resource loading, assignee selectors.
- `src/pages/`: one screen per domain, using API-backed reads and writes.
- `src/main.tsx`: session, role-aware shell and hash navigation.
- `src/styles.css`: responsive neutral theme with no external font or UI library dependencies.

JWT is stored in sessionStorage, cleared on sign-out or authenticated 401; it is not an HttpOnly cookie. Critical create/approve forms use an idempotency key retained during retries of the same open form. Reopening a form creates a new key, so inspect the record after an ambiguous failure before starting a new operation. Do not log passwords or tokens. Frontend displays server error codes without echoing sensitive validation input. The backend remains responsible for data scope, state transitions and atomicity.

## Verification status

Sandbox: exact frontend source transpiled using installed TypeScript 5.8.3; strict application type check against temporary minimal React/Vite declarations. Chromium offline harness using React 19.1.1 and HTTP requests proxied through a test binding to actual FastAPI + in-memory SQLite migrated and seeded with previous Slice 1/2 archives. The harness was necessary because direct browser localhost navigation and npm registry downloads were blocked. Two browser workflow groups covered all three roles, scope, school registration/qualification/assignment, agreement creation/approval, milestone completion, evidence upload/review/download request, parent case lifecycle, PTA completion and no page-level horizontal overflow at 390px/1440px. CORS preflight for trusted and untrusted origins checked via HTTP. Source installer repeat-run tested. No real PostgreSQL or PowerShell execution in the sandbox. Official React/Vite types, npm dependency resolution, production bundle and native browser download save need local verification. No sandbox runtime or test password is included in the delivered frontend.
