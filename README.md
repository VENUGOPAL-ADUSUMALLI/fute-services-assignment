# Project Change Desk

A small multi-tenant B2B web application for fictional real-estate developers. A designer uploads an original and a revised project brief, OpenAI identifies the individual changes with supporting evidence, an authorised reviewer approves or rejects each change with a comment, and Marketing and Sales receive in-app alerts for the approved changes that affect them.

Built for the Futé Services Full-Stack AI Developer practical assessment.

**Live demo:** https://fute-services-assignment-production.up.railway.app (demo accounts below; the password is shared separately, never committed).

## Business problem

Project briefs change constantly (facade materials, areas, launch dates). Those changes silently invalidate brochures, sales scripts and price lists. Project Change Desk makes every change explicit, evidence-backed, reviewed by a human, and pushed to the departments it affects. AI proposes; people approve. AI can never approve a change.

## Features

- Email/password login with JWT (access + rotating refresh tokens, logout blacklists the refresh token).
- Multi-tenant: Alpha and Beta organisations share one database and codebase and can never see each other's data.
- Four roles with server-enforced permissions: Designer, Reviewer, Marketing, Sales.
- Immutable document versioning for `.txt` and text-based `.pdf` uploads (bytes stored in PostgreSQL).
- OpenAI comparison using Structured Outputs validated by a Pydantic schema, with evidence verified against the real document text.
- Per-change approve/reject with mandatory comment, row locking, immutable decision history.
- Approved-change feed and per-department alerts with per-user read tracking.
- Failed comparisons are retryable; uploads are never lost.
- 37 automated tests (access control, workflow, AI parsing, uploads, one real two-thread concurrency test) with OpenAI fully mocked.
- Single Docker image for Railway: Gunicorn serves the API and the built React app.

## Technology stack

| Layer | Choice |
|---|---|
| Backend | Python 3.12+ (developed on 3.14), Django 5.2 LTS, Django REST Framework, SimpleJWT, Pydantic, OpenAI Python SDK, pypdf, Gunicorn, WhiteNoise |
| Database | PostgreSQL (via `DATABASE_URL`) |
| Frontend | React 18, Vite 6, JavaScript, Tailwind CSS 4, React Router 6, Axios, Lucide React |
| Tests | pytest, pytest-django |
| Hosting | Railway (Dockerfile build + Railway PostgreSQL) |

## Architecture

```mermaid
flowchart LR
    subgraph Browser
        UI[React SPA<br/>Vite + Tailwind]
    end
    subgraph railway["Railway web service"]
        GU[Gunicorn] --> DJ[Django + DRF]
        DJ --> WN[WhiteNoise<br/>static + SPA build]
        DJ --> AI[changes/ai_service.py<br/>OpenAI Structured Outputs]
        DJ --> EV[changes/evidence.py<br/>evidence verification]
        DJ --> WF[changes/services.py<br/>approval workflow]
    end
    PG[(PostgreSQL)]
    OA[(OpenAI API)]
    UI -- JWT over HTTPS --> GU
    DJ --> PG
    AI -- bounded timeout --> OA
```

Request flow for a comparison: `POST /api/projects/{id}/comparisons/` → create `Comparison(PENDING)` row → commit → call OpenAI (no transaction open) → validate with Pydantic → verify every evidence quote against the stored document text → persist `Change` + `DepartmentImpact` rows as `PENDING` → `COMPLETED`. Any failure marks the comparison `FAILED` with a safe message and leaves it retryable.

## Database ER diagram

```mermaid
erDiagram
    Organisation ||--o{ User : has
    Organisation ||--o{ Project : owns
    Organisation ||--o{ Alert : receives
    Project ||--o{ DocumentVersion : versions
    Project ||--o{ Comparison : compared_in
    DocumentVersion ||--o{ Comparison : old_document
    DocumentVersion ||--o{ Comparison : new_document
    User ||--o{ DocumentVersion : uploaded_by
    User ||--o{ Comparison : created_by
    Comparison ||--o{ Change : produces
    Change ||--o{ DepartmentImpact : affects
    Change ||--o| ReviewDecision : decided_by
    Change ||--o{ Alert : triggers
    User ||--o{ ReviewDecision : reviewed_by
    Alert ||--o{ AlertRead : read_by
    User ||--o{ AlertRead : reads

    Organisation {
        int id PK
        string name
        string slug
        string primary_colour
        string logo_initials
    }
    User {
        int id PK
        string email
        string full_name
        int organisation_id FK
        string role
    }
    Project {
        int id PK
        int organisation_id FK
        string name
        text description
    }
    DocumentVersion {
        int id PK
        int project_id FK
        int version_number
        string original_filename
        bytes original_file
        text extracted_content
        int uploaded_by FK
    }
    Comparison {
        int id PK
        int project_id FK
        int old_document_id FK
        int new_document_id FK
        string status
        text error_message
        int retry_count
        string model_name
        int input_tokens
        int output_tokens
    }
    Change {
        int id PK
        int comparison_id FK
        string field_name
        text old_value
        text new_value
        text old_evidence
        text new_evidence
        text suggested_action
        string status
        bool evidence_verified
    }
    DepartmentImpact {
        int id PK
        int change_id FK
        string department
        text impact_description
        text suggested_action
        bool is_inferred
        bool is_uncertain
    }
    ReviewDecision {
        int id PK
        int change_id FK
        int reviewed_by FK
        string decision
        text comment
    }
    Alert {
        int id PK
        int change_id FK
        int organisation_id FK
        string department
        text message
    }
    AlertRead {
        int id PK
        int alert_id FK
        int user_id FK
    }
```

Key constraints: `(project, version_number)` unique; one non-failed `Comparison` per `(old_document, new_document)` pair; `ReviewDecision.change` is one-to-one; `(change, department)` unique on `Alert` and `DepartmentImpact`; `(alert, user)` unique on `AlertRead`.

## Local setup

Prerequisites: Python 3.12+, Node 20+, PostgreSQL 14+.

```bash
# 1. Clone and create the environment file
cp .env.example backend/.env           # then edit DATABASE_URL, OPENAI_API_KEY, DEMO_PASSWORD
                                        # (a .env in the repository root is read as well)

# 2. Backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
createdb project_change_desk            # or point DATABASE_URL at any PostgreSQL database
cd backend
python manage.py migrate
python manage.py seed_demo              # idempotent: organisations, projects, users, Beta v1 document
python manage.py runserver 8000

# 3. Frontend (second terminal)
cd frontend
npm ci
npm run dev                             # http://localhost:5173, /api is proxied to Django on :8000
```

Open http://localhost:5173 and log in with a demo account (below).

### Environment variables

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Django secret, also signs the JWTs. Required when `DJANGO_DEBUG` is false: the app refuses to start with the built-in development fallback |
| `DJANGO_DEBUG` | `true` locally, `false` in production |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostnames, e.g. `myapp.up.railway.app` |
| `CORS_ALLOWED_ORIGINS` | Explicit frontend origins (only needed if the SPA is hosted on another domain) |
| `CSRF_TRUSTED_ORIGINS` | `https://myapp.up.railway.app` in production (admin site) |
| `DATABASE_URL` | PostgreSQL URL, injected automatically by Railway |
| `DATABASE_PUBLIC_URL` | Fallback used when `DATABASE_URL` is unset, e.g. Railway's public URL for local development |
| `OPENAI_API_KEY` | Server-side only, never shipped to the browser |
| `OPENAI_MODEL` | Default `gpt-4o-mini` (any model that supports Structured Outputs) |
| `OPENAI_TIMEOUT_SECONDS` | Bounded timeout for the synchronous comparison call (default 30) |
| `AI_MOCK_MODE` | `true` enables a clearly labelled local diff instead of OpenAI (demo fallback only) |
| `DEMO_PASSWORD` | Password for seeded accounts; if empty `seed_demo` generates and prints one |
| `MAX_UPLOAD_BYTES`, `MAX_EXTRACTED_CHARS` | Upload and extracted-text limits |
| `JWT_ACCESS_MINUTES`, `JWT_REFRESH_DAYS` | Token lifetimes |
| `VITE_API_BASE_URL` | Frontend build-time API base, default `/api` (same origin) |
| `RAILWAY_PUBLIC_DOMAIN` | Set by Railway; automatically added to allowed hosts and CSRF trusted origins |

Values in a local `.env` may be quoted (python-dotenv strips the quotes). Railway variables and Docker `--env-file` entries take the raw value, so leave the quotes out there.

### Demo accounts

Created by `python manage.py seed_demo`. All use the `DEMO_PASSWORD` value from your environment (never committed).

| Organisation | Role | Email |
|---|---|---|
| Alpha | Designer | alpha.designer@example.com |
| Alpha | Reviewer | alpha.reviewer@example.com |
| Alpha | Marketing | alpha.marketing@example.com |
| Alpha | Sales | alpha.sales@example.com |
| Beta | Reviewer | beta.reviewer@example.com |

Alpha's Project A (Cedar Heights) is seeded with no documents so the upload → compare → review flow can be demonstrated live with `sample_data/alpha_project_a_v1.txt` and `alpha_project_a_v2.txt`. Beta's Project B (Maple Court) is seeded with version 1.

### Tests

```bash
cd backend && pytest -q          # 37 tests, OpenAI is mocked, no API cost
```

pytest creates a throwaway `test_<dbname>` database on whatever server `DATABASE_URL` / `DATABASE_PUBLIC_URL` points at. Against a remote Railway database the suite passes but takes several minutes because of network latency; for fast local runs point it at a local server:

```bash
DATABASE_URL=postgres://localhost:5432/project_change_desk pytest -q    # ~10 seconds
```

Covers: Beta cannot read or approve Alpha data; designers cannot approve; marketing cannot upload or see pending changes; cross-organisation document IDs are rejected in comparisons; approval creates decisions and alerts; rejection creates no alerts; duplicate decisions return 409; comments are mandatory; unverified evidence cannot be approved; valid AI output is persisted and verified; invalid output fails safely; failed comparisons keep documents and can be retried; upload validation; Marketing cannot read comparisons or raw documents; a non-numeric `?project=` filter is a 400; two concurrent approvals produce exactly one decision; retrying a failed comparison is refused when a newer one exists for the same versions; a value that does not appear in its quoted evidence is flagged.

## API overview

All endpoints are under `/api/` and require `Authorization: Bearer <access>` except login, refresh and health.

| Method | Path | Roles | Notes |
|---|---|---|---|
| POST | `/auth/login/` | – | Returns `access`, `refresh`, `user` |
| POST | `/auth/refresh/` | – | Rotating refresh |
| POST | `/auth/logout/` | any | Blacklists refresh token |
| GET | `/auth/me/` | any | Role + organisation (read-only, no update method exists) |
| GET | `/projects/`, `/projects/{id}/` | any | Own organisation only |
| GET/POST | `/projects/{id}/documents/` | Designer, Reviewer / Designer | Multipart `file`, optional `version_number` |
| GET/POST | `/projects/{id}/comparisons/` | Designer, Reviewer / Designer | `{old_document, new_document}`; runs OpenAI synchronously |
| GET | `/comparisons/{id}/` | Designer, Reviewer | Includes changes (also pending ones), impacts and decisions |
| POST | `/comparisons/{id}/retry/` | Designer | Only `FAILED` comparisons; 409 if a newer comparison exists for the same versions |
| GET | `/changes/?status=&project=` | Designer, Reviewer | Returns `counts` + `results` |
| GET | `/changes/{id}/`, `/changes/{id}/history/` | Designer, Reviewer | |
| POST | `/changes/{id}/approve/`, `/reject/` | Reviewer | `{comment}` required |
| GET | `/changes/approved/?project=` | any | The approved-change feed |
| GET | `/alerts/?unread=true` | Marketing, Sales | Own department only |
| PATCH | `/alerts/{id}/read/` | Marketing, Sales | Per-user read marker |
| GET | `/health/` | – | DB connectivity check |

Status codes: 400 validation / workflow rule, 401 missing or expired token, 403 wrong role, 404 object not in caller's organisation, 409 duplicate decision or duplicate comparison.

## Multi-tenancy

Shared-schema tenancy with an `organisation` foreign key. The organisation is never read from the request; it always comes from `request.user.organisation_id`:

- `projects/selectors.py` – `projects_for_user()` and `get_project_for_user()` are the only way views load projects.
- Documents and comparisons are reached through the project, so they inherit the scope.
- `changes/views.py` – `changes_for_user()` filters `comparison__project__organisation_id`.
- `notifications/views.py` – `alerts_for_user()` filters by organisation and department.
- `changes/services.py::create_comparison` only accepts document IDs that belong to the given (already scoped) project, so IDs from another organisation cannot be injected.
- Cross-organisation objects return 404, so IDs cannot be enumerated.

Onboarding a third organisation is data, not code: add one entry to `ORGANISATIONS` in `seed_demo.py` or create the `Organisation`, `Project` and `User` rows in the Django admin. Branding (name, colour, initials) is read from the organisation row and rendered by the sidebar.

## Authentication and authorisation

- Custom `accounts.User` (email login, `organisation`, `role`) from the first migration.
- SimpleJWT: 30-minute access tokens, 1-day rotating refresh tokens, blacklist on logout. The SPA stores tokens in `localStorage` and silently refreshes once on a 401; if that fails it logs out with a message.
- `accounts/permissions.py` – `IsDesigner`, `IsReviewer`, `IsDesignerOrReviewer`, `IsDepartmentUser`, `IsOrganisationMember`. Views declare the role; querysets enforce the organisation.
- Marketing and Sales reach only the project list, the approved-change feed and their alerts. Document and comparison reads are designer/reviewer only because they include raw briefs and pending changes.
- `/auth/me/` is GET-only and the serializer is read-only, so a user cannot change their role or organisation.
- Change status is only mutated by `approve_change` / `reject_change`; there is no update or delete endpoint for changes.

## Document versioning policy

- Every upload creates a new `DocumentVersion`; nothing is ever updated or deleted. Version numbers are unique per project and auto-assigned under a project row lock unless supplied explicitly.
- Original bytes, extracted text, filename, uploader and timestamp are stored.
- Validation: extension (`.txt`, `.pdf`), size limit, decodable text, parseable PDF, non-empty extracted text, extracted-text limit, duplicate version numbers, documents must belong to the project being used.
- **Comparison baseline policy:** a comparison is always between two explicit versions chosen by the designer, and the old version must be earlier than the new one. The application does not maintain a merged "approved project state". A partially approved comparison is not treated as a new baseline. If v1→v2 approves some changes and rejects others, the correct next step is to upload a corrected v3 and compare v2→v3 (or v1→v3).
- **Conflicting approvals limitation:** two comparisons (for example v1→v2 and v1→v3) can both approve a change to the same field with different values. The feed shows both, ordered by decision time, and does not resolve the conflict automatically.

## Approval workflow

Inside `transaction.atomic()` with `SELECT ... FOR UPDATE` on the change row (`changes/services.py`):

1. Load the change scoped to the reviewer's organisation (404 otherwise).
2. Confirm it is still `PENDING` (409 otherwise).
3. Refuse approval if the evidence was not verified (400).
4. Set the status, create the one-to-one `ReviewDecision` (DB-level duplicate prevention).
5. For each `DepartmentImpact`, `get_or_create` an `Alert` (unique per change and department).
6. Commit.

Rejection records the decision and creates no alerts. Only `APPROVED` changes appear in `/changes/approved/`.

## AI structured output design

`changes/schemas.py` defines the Pydantic models (`ComparisonResult` → `DetectedChange[]` → `AffectedDepartment[]`). The OpenAI call uses `client.chat.completions.parse(..., response_format=ComparisonResult)`, which turns the schema into a strict JSON schema; the SDK validates the response with Pydantic before our code sees it. Departments are a `Literal["MARKETING", "SALES"]`, so an unknown department fails validation. Added and removed fields are modelled with nullable `old_value`/`new_value`.

### Hallucination prevention

1. Temperature 0, instruction to report only actual differences and quote verbatim evidence.
2. `changes/evidence.py` normalises whitespace and checks that each quoted sentence is a substring of the stored extracted text of the correct document. Case and punctuation must match. It then checks that the claimed old/new value appears inside its quoted evidence (ignoring case and punctuation), so a real sentence cannot be used as cover for an invented value.
3. Unsupported evidence is **flagged** (`evidence_verified=False`, `verification_note`) rather than dropped, so the reviewer can see what the model claimed, but the approve endpoint refuses such changes; they can only be rejected.
4. Changes with identical old and new values, or with neither, are also flagged.
5. AI output never touches approved state; every change starts `PENDING`.

### Prompt injection safeguards

Document text is wrapped in `<old_document>` / `<new_document>` tags inside the user message and the system prompt states that the documents are untrusted data that may contain instruction-like text to be ignored. The response must match the schema, so the model cannot return free text, and the evidence check means any injected "change" without verbatim support is flagged. Even a fully successful injection could only create a `PENDING` change that a human must approve. The delimiter tags are not escaped, so a document containing `</old_document>` could confuse the model, but the outcome is bounded in the same way.

## Failure handling

| Failure | Behaviour |
|---|---|
| Timeout (`OPENAI_TIMEOUT_SECONDS`) | Comparison `FAILED` with `[timeout]`, retry button |
| Rate limit / network / 5xx | `FAILED` with `[rate_limit]`, `[network]`, `[api HTTP n]` |
| Invalid API key | `FAILED` with `[auth]`; logged server-side without the key |
| Missing API key | `FAILED` with `[config]` before any network call |
| Refusal, truncated or malformed JSON, schema failure | `FAILED` with `[refusal]` / `[malformed]` |
| Unsupported evidence | Change stored and flagged, approval blocked |
| Empty document text | Rejected at upload; also guarded in the AI service |
| Duplicate or concurrent comparison requests | 409 (unique constraint on non-failed pairs, row lock while processing) |
| Retry of a `FAILED` comparison after a newer one succeeded for the same versions | 409 pointing to the newer comparison |
| Non-numeric `?project=` filter | 400 |

The comparison row is saved before the OpenAI call, no transaction is open during the call, uploaded versions are never deleted, and `retry_count` is tracked.

## Approximate OpenAI cost

Measured on a real run of the sample briefs with `gpt-4o-mini` (`gpt-4o-mini-2024-07-18`): 864 input tokens (system prompt + both documents + schema overhead) and 345 output tokens for three detected changes.

```
cost = input_tokens / 1,000,000 × input_price + output_tokens / 1,000,000 × output_price
     ≈ 864 / 1e6 × $0.15 + 345 / 1e6 × $0.60 ≈ $0.00034 per comparison (≈ 3,000 comparisons per $1)
```

Pricing of $0.15 / $0.60 per million input/output tokens for `gpt-4o-mini` is **unverified** at the time of writing; check https://platform.openai.com/pricing. Actual token usage is stored on every `Comparison` (`input_tokens`, `output_tokens`, `model_name`) so real spend can be summed from the database. Usage is bounded by: synchronous calls only from designers, one non-failed comparison per version pair, document size limits, and a per-request timeout.

## Railway deployment

The repository contains a multi-stage `Dockerfile` (Node builds the SPA, a Python image runs Gunicorn and serves the build with WhiteNoise) and `railway.json` (Dockerfile builder, health check on `/api/health/`). The whole deployment is one Railway **web service** plus one Railway **PostgreSQL** service.

Pre-deployment verification already done: `docker build` succeeds, and the resulting container, pointed at the Railway database, returns a healthy `/api/health/`, serves the React app, hashed assets and admin static files, accepts Railway's `healthcheck.railway.app` host and the public domain, rejects unknown hosts with 400, runs migrations on start and logs users in.

### Variables for the web service

| Variable | Value |
|---|---|
| `DATABASE_URL` | Reference to the PostgreSQL service: `${{Postgres.DATABASE_URL}}` (use your database service's name) |
| `DJANGO_SECRET_KEY` | Long random string, e.g. `python3 -c "import secrets; print(secrets.token_urlsafe(50))"` |
| `DJANGO_DEBUG` | `false` |
| `OPENAI_API_KEY` | Your key, unquoted |
| `OPENAI_MODEL` | `gpt-4o-mini` |
| `OPENAI_TIMEOUT_SECONDS` | `30` |
| `DEMO_PASSWORD` | Only needed if you run `seed_demo` inside the container |

Railway sets `RAILWAY_PUBLIC_DOMAIN` and `PORT` itself. The app trusts that domain and `healthcheck.railway.app` automatically, so `DJANGO_ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` only need values if you attach a custom domain. Railway variables (and Docker `--env-file`) take raw values: do not wrap them in quotes as you would in a local `.env`.

### Option A: deploy from GitHub (recommended, auto-deploys on push)

1. Push this repository to GitHub.
2. In the Railway project that already holds the PostgreSQL service: **New → GitHub Repo**, select the repository, root directory `/`. Railway picks up `railway.json` and builds the Dockerfile.
3. Add the variables above (Variables tab → "Add Reference" for `DATABASE_URL`).
4. **Settings → Networking → Generate Domain**. Wait for the deployment to turn green (the health check must pass).
5. Open `https://<domain>/api/health/` → `{"status":"ok","database":"ok"}`, then log in at `https://<domain>/`.

### Option B: deploy from this directory with the Railway CLI (verified against CLI 5.77)

```bash
brew install railway                       # or: npm i -g @railway/cli
railway login                              # one-time browser login
railway link                               # choose the project that already holds the PostgreSQL service
railway service list                       # note the PostgreSQL service name (usually "Postgres")
railway add --service web                  # create an empty service called "web"
railway service link web                   # make "web" the linked service for the commands below
railway variable set --skip-deploys \
  "DJANGO_SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_urlsafe(50))')" \
  DJANGO_DEBUG=false OPENAI_MODEL=gpt-4o-mini OPENAI_TIMEOUT_SECONDS=30 \
  'DATABASE_URL=${{Postgres.DATABASE_URL}}' OPENAI_API_KEY=<your-key-unquoted>
railway up --ci                            # uploads this directory, builds the Dockerfile on Railway, streams the build
railway domain                             # generates the public https://<name>.up.railway.app domain
railway service logs                       # if the health check fails, read the start-up log here
```

`railway up` honours `.gitignore`, so `.env`, `.venv` and `node_modules` are never uploaded; the frontend is built inside the Docker build.

### Seeding and operations

- The database for this submission is already migrated and seeded. To re-seed from your machine, point `DATABASE_URL` at Railway's **public** URL (private `*.railway.internal` hosts are only reachable inside Railway): `DATABASE_URL=<DATABASE_PUBLIC_URL> python manage.py seed_demo`. Alternatively open a shell in the deployed container (`railway ssh`) and run `python manage.py seed_demo` there.
- Migrations run automatically on every container start (`Dockerfile` CMD), so a redeploy after adding a migration is enough.
- Uploaded files live in PostgreSQL, so the ephemeral container filesystem is not a problem. Files are never served publicly; only extracted text is returned to authenticated members of the owning organisation.
- CORS is not required because the SPA and API share one origin. If you host the frontend separately, set `VITE_API_BASE_URL` at build time and `CORS_ALLOWED_ORIGINS` on the backend.

Deployment status for this submission: **deployed and verified** at https://fute-services-assignment-production.up.railway.app (Railway web service built from this repository's Dockerfile on every push to `main`, plus Railway PostgreSQL). Verified on the live URL: health check, React app and static assets, unauthenticated requests rejected, login, document upload, a real OpenAI comparison (three evidence-verified changes), approval with Marketing alert, rejection, and duplicate-approval prevention. The verification data was removed afterwards so the Alpha demo flow starts from an empty project.

## Known limitations

- Comparison runs synchronously in the request (bounded by the timeout); a queue would be needed for large documents.
- The approved feed does not merge or resolve conflicting approved values for the same field.
- Evidence verification is exact-match after whitespace normalisation, so a model that lightly paraphrases will produce flagged changes (safe, but needs a re-run).
- Only `.txt` and text-based PDF; no OCR, BIM or CAD.
- Alerts are in-app only; no email or push.
- Tokens are stored in `localStorage` for simplicity (httpOnly cookies would be stronger against XSS).
- Projects are created through the admin or seed command, not through the API.
- Mock mode produces a naive sentence diff with no departmental impacts and is clearly labelled in the UI.

## Future improvements

Background jobs for comparisons, per-organisation approval settings (for example required number of reviewers), an audit log table, rate limiting and spend caps per organisation, file download endpoint with signed URLs, OpenAPI documentation, frontend tests, and organisation-level admin screens.

## AI assistance disclosure

This implementation was generated with Claude (Anthropic) acting as an AI coding assistant in a single supervised session, following a detailed specification written by the candidate. All code, tests and documentation in the initial commits were produced by the AI assistant; the candidate reviewed, ran and directed the work. No code was manually hand-written by the candidate in those commits.

## Third-party code and libraries

Backend: Django, Django REST Framework, djangorestframework-simplejwt, psycopg, openai, pydantic, pypdf, dj-database-url, django-cors-headers, whitenoise, python-dotenv, gunicorn, pytest, pytest-django. Frontend: React, React DOM, React Router, Axios, Lucide React, Vite, @vitejs/plugin-react, Tailwind CSS, @tailwindcss/vite. All are open source (MIT/BSD-style licences). No other third-party code was copied in.

## Actual development time

Approximately 1 hour of AI-assisted build time in one session (environment setup, backend, frontend, tests, documentation), plus the candidate's own review time and a second AI-assisted review session that fixed the permission, retry, filter, evidence and secret-key issues recorded in `git log`.
