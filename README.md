# Project Change Desk

A multi-tenant web application for fictional real-estate developers. A designer uploads an original and a revised project brief, OpenAI lists the individual changes with supporting evidence from both versions, an authorised reviewer approves or rejects each change with a comment, and Marketing and Sales see the approved changes plus in-app alerts for their department. AI proposes; people approve. The AI can never alter an approved state.

Built for the Futé Services Full-Stack AI Developer practical assessment. Two organisations (Alpha and Beta) share one codebase and one database and can never see each other's data. The live URL and demo accounts are shared with the reviewers separately and are deliberately not published here.

## Technology stack

- **Backend:** Python 3.12+, Django 5.2, Django REST Framework, SimpleJWT, Pydantic, OpenAI Python SDK, pypdf, Gunicorn, WhiteNoise, PostgreSQL
- **Frontend:** React 18, Vite, JavaScript, Tailwind CSS 4, React Router, Axios, Lucide React
- **Tests:** pytest + pytest-django (OpenAI fully mocked)
- **Hosting:** one Docker image on Railway + Railway PostgreSQL

## Project structure

```text
project-change-desk/
├── backend/
│   ├── config/            # settings, URL routing, health check, SPA view
│   ├── accounts/          # custom User (email login, organisation, role), JWT views, permission classes
│   ├── organisations/     # Organisation (tenant + branding), seed_demo command
│   ├── projects/          # Project model and organisation-scoped selectors
│   ├── documents/         # DocumentVersion (immutable uploads), TXT/PDF text extraction
│   ├── changes/           # Comparison, Change, DepartmentImpact, ReviewDecision,
│   │                      # OpenAI service, evidence verification, approval workflow
│   ├── notifications/     # Alert and per-user read tracking
│   ├── tests/             # pytest suite
│   ├── manage.py
│   └── requirements.txt   # pinned versions
├── frontend/
│   ├── src/api/           # axios client with JWT refresh, endpoint functions
│   ├── src/components/    # Sidebar, Header, StatusBadge, DataTable, Modal, ChangeDetails, ...
│   ├── src/context/       # auth context          src/hooks/  useAuth, useApi
│   ├── src/pages/         # Login, Designer, Project, Comparison, Reviewer, Department dashboards
│   ├── src/routes/        # role-based protected routes
│   └── package.json       # lockfile committed
├── sample_data/           # the three synthetic briefs from the assessment
├── Dockerfile             # Node build stage + Python/Gunicorn stage
├── railway.json           # Railway build and health-check settings
├── .env.example           # every environment variable name
└── README.md
```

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

Comparison flow: create the `Comparison` row → commit → call OpenAI with a bounded timeout (no transaction open) → validate the response against a Pydantic schema → verify every quoted evidence sentence against the stored document text → save `Change` rows as `PENDING`. Any failure marks the comparison `FAILED` with a safe message and keeps it retryable.

## Data model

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
```

Key constraints: `(project, version_number)` unique; one non-failed `Comparison` per `(old_document, new_document)` pair; `ReviewDecision.change` is one-to-one; `(change, department)` unique on `Alert` and `DepartmentImpact`; `(alert, user)` unique on `AlertRead`.

Every table is reachable from an `Organisation` through foreign keys, and every queryset is filtered by the authenticated user's organisation. The schema is defined by the migrations in each app's `migrations/` folder.

## Run locally

Prerequisites: Python 3.12+, Node 20+, PostgreSQL 14+.

```bash
cp .env.example backend/.env            # fill in DATABASE_URL, OPENAI_API_KEY, DEMO_PASSWORD

# backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
createdb project_change_desk            # or point DATABASE_URL at any PostgreSQL database
cd backend
python manage.py migrate
python manage.py seed_demo              # idempotent: Alpha and Beta, their projects and demo users
python manage.py runserver 8000

# frontend (second terminal)
cd frontend
npm ci
npm run dev                             # http://localhost:5173, /api is proxied to Django
```

`seed_demo` creates the Alpha Designer, Alpha Reviewer, Alpha Marketing, Alpha Sales and Beta Reviewer accounts with the password from `DEMO_PASSWORD` (if it is empty a random one is generated and printed once). Alpha's project starts with no documents so the upload → compare → review flow can be demonstrated with the files in `sample_data/`.

## Environment variables

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Signs sessions and JWTs; required when `DJANGO_DEBUG` is false |
| `DJANGO_DEBUG` | `true` locally, `false` in production |
| `DJANGO_ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `CORS_ALLOWED_ORIGINS` | Only needed for custom domains or a separately hosted frontend |
| `DATABASE_URL` (or `DATABASE_PUBLIC_URL`) | PostgreSQL connection string |
| `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENAI_TIMEOUT_SECONDS` | OpenAI access, model (default `gpt-4o-mini`) and request timeout |
| `AI_MOCK_MODE` | `true` enables a clearly labelled local diff instead of OpenAI (demo fallback only) |
| `DEMO_PASSWORD` | Password for the seeded demo accounts |
| `MAX_UPLOAD_BYTES`, `MAX_EXTRACTED_CHARS` | Upload and extracted-text limits |
| `JWT_ACCESS_MINUTES`, `JWT_REFRESH_DAYS` | Token lifetimes |

All values come from the environment (`backend/.env` locally, Railway variables in production). No secret is committed.

## Tests

```bash
cd backend && pytest -q
```

Covers organisation isolation, role permissions, the approval workflow (including a two-thread concurrency test), AI output parsing and evidence verification, failure handling and retry, and upload validation. OpenAI is mocked, so the suite costs nothing. pytest creates a `test_<dbname>` database on the server `DATABASE_URL` points at; for fast runs use a local database: `DATABASE_URL=postgres://localhost:5432/project_change_desk pytest -q`.

## API overview

All endpoints are under `/api/` and need `Authorization: Bearer <access>` except login, refresh and health.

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

## How the main rules are enforced

- **Organisation isolation:** the organisation always comes from the authenticated user, never from the request. Every queryset goes through organisation-scoped helpers, and objects outside the caller's organisation return 404.
- **Roles:** DRF permission classes per role (`accounts/permissions.py`). Designers upload and run comparisons, reviewers decide, Marketing and Sales only read the approved feed and their alerts. Users cannot change their own role or organisation.
- **Versioning:** every upload is a new immutable `DocumentVersion` with a unique version number per project; nothing is overwritten.
- **Approval:** approve and reject run inside `transaction.atomic()` with a row lock; one `ReviewDecision` per change is enforced by the database; alerts are unique per change and department. There is no CRUD endpoint for change status.
- **AI output:** OpenAI Structured Outputs with a Pydantic schema; every quoted evidence sentence must appear verbatim (whitespace-normalised) in the stored document text and must contain the claimed value, otherwise the change is flagged and cannot be approved. Document text is treated as untrusted data in the prompt.
- **Failures:** timeouts, rate limits, bad credentials, network errors, refusals and schema failures all become a `FAILED` comparison with a safe message; uploads are never deleted and the comparison can be retried.


## AI usage and cost

Model: `gpt-4o-mini` via the official OpenAI Python SDK, temperature 0, one synchronous call per comparison. A real run on the sample briefs used 864 input and 345 output tokens. With list prices of $0.15 / $0.60 per million input / output tokens (unverified, check https://platform.openai.com/pricing) that is about $0.00034 per comparison. Token usage is stored on every `Comparison` row so real spend can be summed.

## Deployment

One Railway web service built from the `Dockerfile` (Node builds the React app, Gunicorn serves the API and the build through WhiteNoise) plus Railway PostgreSQL. Uploaded files are stored in PostgreSQL, so the ephemeral container filesystem is not an issue, and they are never served publicly. Set `DATABASE_URL`, `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=false`, `OPENAI_API_KEY`, `OPENAI_MODEL` and `OPENAI_TIMEOUT_SECONDS` on the web service; Railway's generated domain and health-check host are trusted automatically, migrations run on every container start and `/api/health/` is the health check.

## Known limitations

- Comparison runs synchronously in the request (bounded by the timeout); a queue would be needed for large documents.
- The approved feed does not merge or resolve conflicting approved values for the same field.
- Evidence verification is exact-match after whitespace normalisation, so a model that lightly paraphrases will produce flagged changes (safe, but needs a re-run).
- Only `.txt` and text-based PDF; no OCR, BIM or CAD.
- Alerts are in-app only; no email or push.
- Tokens are stored in `localStorage` for simplicity (httpOnly cookies would be stronger against XSS).
- Projects are created through the admin or seed command, not through the API.
- Mock mode produces a naive sentence diff with no departmental impacts and is clearly labelled in the UI.

## Disclosures

**AI assistance.** This implementation was generated with Claude (Anthropic) acting as an AI coding assistant in a single supervised session, following a detailed specification written by the candidate. All code, tests and documentation in the initial commits were produced by the AI assistant; the candidate reviewed, ran and directed the work. No code was manually hand-written by the candidate in those commits.

**Third-party code.** Backend: Django, Django REST Framework, djangorestframework-simplejwt, psycopg, openai, pydantic, pypdf, dj-database-url, django-cors-headers, whitenoise, python-dotenv, gunicorn, pytest, pytest-django. Frontend: React, React DOM, React Router, Axios, Lucide React, Vite, @vitejs/plugin-react, Tailwind CSS, @tailwindcss/vite. All are open source (MIT/BSD-style licences). No other third-party code was copied in.

**Development time.** Approximately 1 hour of AI-assisted build time in one session (environment setup, backend, frontend, tests, documentation), plus the candidate's own review time and a second AI-assisted review session that fixed the permission, retry, filter, evidence and secret-key issues recorded in `git log`.
