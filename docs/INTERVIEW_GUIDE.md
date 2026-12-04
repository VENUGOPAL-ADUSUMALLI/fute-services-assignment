# Interview guide – Project Change Desk

A walkthrough of how the application works and why, written for the 30-minute live review. File paths are relative to the repository root.

## 1. How the complete application works

1. **Login** – `POST /api/auth/login/` (`backend/accounts/views.py`) returns a JWT pair plus the user's role and organisation. The SPA (`frontend/src/context/AuthContext.jsx`) stores the tokens and routes the user to their dashboard by role (`frontend/src/routes/roles.js`).
2. **Projects** – `ProjectViewSet` (`backend/projects/views.py`) lists only `request.user.organisation`'s projects via `projects/selectors.py`.
3. **Upload** – `ProjectDocumentsView` (`backend/documents/views.py`) → `documents/services.py::create_document_version` → `documents/extraction.py::extract_text` validates and extracts text. A new immutable `DocumentVersion` row stores the bytes and text.
4. **Compare** – `ProjectComparisonsView.post` → `changes/services.py::create_comparison` (validation, PENDING row) → `run_comparison` (PROCESSING → OpenAI via `changes/ai_service.py` → evidence check via `changes/evidence.py` → `Change` + `DepartmentImpact` rows → COMPLETED or FAILED).
5. **Review** – Reviewer dashboard (`frontend/src/pages/ReviewerDashboard.jsx`) calls `POST /api/changes/{id}/approve/` or `/reject/` → `approve_change` / `reject_change` in `changes/services.py`.
6. **Feed + alerts** – approval creates `Alert` rows per impacted department; Marketing/Sales dashboards (`frontend/src/pages/DepartmentDashboard.jsx`) read `/api/changes/approved/` and `/api/alerts/`.

## 2. How organisation isolation is enforced

- The organisation is never taken from the request body or URL. It is always `request.user.organisation_id`.
- Every queryset starts from a scoped helper: `projects_for_user`, `comparisons_for_user`, `changes_for_user`, `alerts_for_user`. There is no view that calls `Project.objects.all()`.
- Child objects are reached through their parent: documents and comparisons through the project, changes through `comparison__project__organisation_id`.
- Foreign keys supplied by the client (the two document IDs in a comparison) are re-validated inside the already scoped project in `create_comparison`.
- Objects outside the caller's organisation return **404**, not 403, so IDs reveal nothing. Role violations return **403**. Missing or expired tokens return **401**.
- Tests: `backend/tests/test_access_control.py`.

Demo: log in as Beta Reviewer, call `GET /api/projects/1/` (Alpha's project) → 404; open `/projects/1` in the browser → "Not found" error.

## 3. How RBAC is implemented

- `accounts.models.Role` has four values. The custom user has one role and one organisation.
- `accounts/permissions.py` has small permission classes (`IsDesigner`, `IsReviewer`, `IsDesignerOrReviewer`, `IsDepartmentUser`, `IsOrganisationMember`) that check `user.role in allowed_roles`.
- Each view sets `permission_classes`; views that mix read and write (documents, comparisons) override `get_permissions()` so GET is for designers and reviewers and POST is designer-only. Marketing and Sales only use the project list, the approved feed and alerts, so they never see raw briefs or pending changes.
- Users cannot edit their own role or organisation: `/api/auth/me/` is GET-only and `UserSerializer` is read-only.
- The frontend hides controls by role for convenience (`ProtectedRoute`, sidebar), but every rule is also enforced on the server.

Demo: as Alpha Designer, `POST /api/changes/{id}/approve/` → 403.

## 4. How duplicate approvals are prevented

Three layers in `changes/services.py`:

1. `transaction.atomic()` + `select_for_update()` locks the change row, so two concurrent reviewers serialise; the second sees the status is no longer PENDING and gets 409.
2. `ReviewDecision.change` is a `OneToOneField`, so even a bug in the service could not insert a second decision.
3. `Alert` has a unique constraint on `(change, department)` and is created with `get_or_create`.

Tests: `test_duplicate_approval_is_prevented` (sequential) and `test_concurrent_approvals_produce_exactly_one_decision` (two real threads, `transaction=True`) in `backend/tests/test_workflow.py`.

## 5. How hallucinations are detected

- The prompt requires verbatim evidence sentences from each document.
- `changes/evidence.py::verify_change` normalises whitespace and checks that the quoted evidence is a substring of the stored `extracted_content` of the right document. Case matters. Added/removed fields may have evidence on one side only, but a value without evidence is unsupported.
- `value_in_evidence` then checks that the claimed value itself appears inside the quoted sentence (ignoring case and punctuation). Quoting the real sentence "Entrance facade: limestone." as evidence for an invented old value "marble" is flagged.
- Unsupported changes are saved with `evidence_verified=False` and a `verification_note`, shown with a red "unverified evidence" tag, and `approve_change` refuses them with 400. The reviewer can only reject them.
- The response is also constrained by the Pydantic schema: unknown departments or missing fields fail validation before persistence.

Test: `test_valid_ai_output_is_persisted_and_evidence_verified` (includes a fabricated "Car parking" change that gets flagged).

## 6. What happens during an AI timeout

1. The `Comparison` row already exists (created and committed before the call).
2. `run_comparison` sets PROCESSING in a short transaction, then calls OpenAI with `timeout=OPENAI_TIMEOUT_SECONDS` and `max_retries=0`, with **no database transaction open**.
3. `openai.APITimeoutError` is caught and mapped to `AIComparisonError("timeout", ...)`.
4. The row is updated to FAILED with `error_message="[timeout] The AI request timed out. Please retry."`.
5. The API still returns 201 with the FAILED comparison; the UI shows the error and a Retry button (designers only). `POST /api/comparisons/{id}/retry/` increments `retry_count` and runs again. If a newer comparison for the same two versions already succeeded, the retry is refused with 409 and the message names that comparison (a failed row never blocks a fresh run, so this situation is legitimate).
6. Uploaded documents are untouched. Diagnose with the server log line `Comparison <id> failed: timeout - ...`.

## 7. How the application can support 100 organisations

- Shared schema: adding an organisation is one `Organisation` row plus users and projects (admin, seed command, or a future onboarding endpoint). No new database, schema, deployment or code.
- Every table that matters has an `organisation_id` path and indexes on it (`User(organisation, role)`, `Alert(organisation, department)`, `Comparison(project, status)`), so queries stay indexed as tenants grow.
- Branding (`name`, `primary_colour`, `logo_initials`) is data, rendered by the sidebar.
- Scaling steps when needed: move the OpenAI call to a background worker, add per-organisation rate limits and token budgets, add a per-organisation settings JSON (for example required reviewers), and consider PostgreSQL row-level security as a second safety net.

## 8. How to add a new department (for example FINANCE)

1. Add `FINANCE` to `changes.models.Department` (alerts and impacts) and, if Finance users need to log in, to `accounts.models.Role`.
2. Add `"FINANCE"` to `DepartmentName` in `changes/schemas.py` so the AI may return it, and mention it in the system prompt's allowed list.
3. `python manage.py makemigrations && python manage.py migrate` (choices change only).
4. Frontend: add the role to `NAV` in `Sidebar.jsx`, `ROLE_HOME` in `routes/roles.js`, and the `roles` list of the `/feed` route in `AppRoutes.jsx`. `IsDepartmentUser.allowed_roles` gets the new role.
5. `User.department` maps a role to its alert department; extend it if the new role should receive alerts.

## 9. Why Django, DRF and PostgreSQL

- Django gives a mature ORM with transactions and row locking, migrations, a custom user model and an admin for onboarding tenants, all of which this workflow needs.
- DRF provides serializers for validation and permission classes for authorisation, keeping views thin and business rules in `services.py` modules.
- PostgreSQL provides the constraints we rely on for correctness (partial unique index on non-failed comparisons, one-to-one decisions, unique alerts), `SELECT FOR UPDATE`, and is Railway's managed database. Storing small document bytes in `bytea` avoids an object store for this assessment.

## 10. How to diagnose deployment failures

1. `GET /api/health/` – 503 means the database is unreachable: check `DATABASE_URL` and the PostgreSQL service.
2. Railway build logs – Node build errors appear in stage 1, pip errors in stage 2 of the `Dockerfile`.
3. Container start logs – `migrate` runs first; a migration error stops Gunicorn. `DisallowedHost` means the request's host is not trusted: Railway's own domain and `healthcheck.railway.app` are trusted automatically via `RAILWAY_PUBLIC_DOMAIN`, custom domains go in `DJANGO_ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS`. A database URL error at start-up usually means a quoted value was pasted into Railway variables.
4. Comparison failures – `error_message` on the comparison carries the category (`[auth]`, `[timeout]`, `[rate_limit]`, `[config]`); the server log has the detail without the key.
5. Blank page – the frontend build is missing from the image (`frontend/dist`); the SPA view returns a plain-text explanation.
6. Local reproduction: `docker build -t pcd . && docker run -p 8000:8000 -e DATABASE_URL=... pcd`.

## 11. What to improve before an enterprise release

- Asynchronous comparisons (queue + worker) with progress polling, retries and dead-lettering.
- Per-organisation spend caps and rate limiting on AI endpoints; alerting on cost.
- httpOnly cookie sessions or short-lived tokens with refresh in cookies; MFA and SSO (SAML/OIDC).
- Audit log for every read and write of sensitive objects; PostgreSQL row-level security as defence in depth.
- Object storage for documents with virus scanning and signed download URLs.
- Multi-reviewer approval policies per organisation; conflict resolution for competing approved values.
- Observability: structured logs, tracing around the OpenAI call, dashboards for failure categories.
- Frontend tests, API contract tests, load testing, and a staging environment.

## 30-minute demonstration script

**0–5 min: architecture and data model**
- Show `README.md` diagrams. Walk through the apps: `accounts`, `organisations`, `projects`, `documents`, `changes`, `notifications`.
- Open `backend/changes/models.py` and explain `Comparison → Change → DepartmentImpact / ReviewDecision / Alert`.

**5–15 min: core workflow**
1. Log in as `alpha.designer@example.com`. Open Project A: Cedar Heights.
2. Upload `sample_data/alpha_project_a_v1.txt` (becomes v1) and `alpha_project_a_v2.txt` (v2). Show version history and the content preview.
3. Select v1 → v2, click Compare. Show the comparison page: status, model, token usage, three changes (facade, clubhouse area, opening date), each PENDING with verified evidence and inferred/uncertain department tags.
4. Log out, log in as `alpha.reviewer@example.com`. Show counts and filters, open "Entrance facade", read evidence side by side, approve with a comment. Reject another change with a comment. Show decision history.
5. Log in as `alpha.marketing@example.com`. Show the approved feed (only the approved change) and the Marketing alert; click to mark it read.

**15–20 min: security**
1. Log in as `beta.reviewer@example.com`. Only Project B is listed. Paste `/projects/1` into the URL bar → not found. With the Beta token call `GET /api/projects/1/` and `POST /api/changes/<id>/approve/` → 404.
2. As Alpha Designer call `POST /api/changes/<id>/approve/` → 403. As Alpha Marketing call `GET /api/changes/?status=PENDING` and `GET /api/comparisons/<id>/` → 403.
3. Mention `pytest` output: 37 tests, run them live if time allows.

**20–25 min: live change (examples the interviewer may pick)**
- New status filter: `ChangeListView.get` already validates against `ChangeStatus.values`; adding `?department=` is a one-line `qs.filter(impacts__department=...)`.
- New validation rule: add a check in `documents/extraction.py::extract_text` or `ReviewCommentSerializer` (for example minimum comment length), then add a test in `tests/test_workflow.py` and run `pytest -k comment`.

**25–30 min: deployment, failure handling, scale**
- `Dockerfile`, `railway.json`, environment variables. `GET /api/health/`.
- Failure handling table in the README; show a FAILED comparison and Retry (set an invalid `OPENAI_API_KEY` locally to reproduce `[auth]`).
- Onboarding 100 organisations: one row per organisation, scoped querysets, indexes, branding as data.

## Discussion question quick answers

- **Where are API keys stored?** Environment variables (`backend/.env` locally, Railway variables in production), read once in `config/settings.py`, used only in `changes/ai_service.py`. Never in the repository, the frontend, logs or error responses. `DJANGO_SECRET_KEY` also signs the JWTs, so `config/settings.py` refuses to start outside DEBUG mode if it is missing.
- **What if the AI invents a change?** It is stored but flagged as unverified, cannot be approved, and is visible to the reviewer with the model's claimed evidence.
- **How is approval bypass prevented?** Only `ChangeApproveView` (reviewer role, same organisation) can change status, through a locked transaction; there is no CRUD endpoint for changes; decisions are one-to-one.
- **Estimating and limiting cost?** Token counts are stored per comparison; the README gives the formula; one non-failed comparison per version pair, size limits and designer-only triggering bound usage.
- **How would another developer run and maintain it?** README setup, `.env.example`, idempotent `seed_demo`, `pytest`, thin views + `services.py` per app, pinned dependencies.
