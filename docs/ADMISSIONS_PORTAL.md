# Multi-school applicant portal and admissions

This guide describes the admissions implementation that is in the repository today. It is intended for engineers extending the portal, school-side review workflows, tenant behavior, and learner enrollment integration.

## At a glance

- The applicant experience is public under `/apply/*`; school staff use the existing school-admin application and admission configuration screens.
- The Django domain is `backend/apps/admissions`. It uses the existing `Tenant`, `Campus`, `AcademicYear`, `Class`, `Student`, and `Parent` models rather than creating competing school or learner records.
- A platform-wide `ApplicantAccount` represents the verified parent or guardian. It is separate from staff/learner `accounts.User` and authenticates with a revocable opaque bearer token.
- Each `AdmissionApplication` belongs to exactly one tenant, opportunity/vacancy, intake and campus selection. One applicant may therefore hold applications at multiple schools without receiving access across those schools.
- School administrators configure an intake, vacancy, published form version and required documents. Published form versions are immutable; drafts retain their original version.
- Admission decisions are separate from enrollment. Only the staff **Admit** action calls the existing student-domain service to create or reuse learner and parent records.

## User journeys

### Applicant

1. The public landing page links to `/apply`. `frontend/src/App.jsx` registers this route outside the authenticated school-admin route tree.
2. The applicant searches the public directory and opens a school. The directory only returns eligible schools that have at least one currently open, published opportunity with a published form.
3. The applicant chooses an opportunity and campus. If not signed in, the portal remembers the intended opportunity and sends them to `/apply/sign-in`.
4. The applicant enters an email address and receives a six-digit one-time code. Verifying the code establishes the platform-level applicant account/session. No Apex Hub staff account or school account is required.
5. The applicant creates or resumes a draft, enters learner and guardian details, answers school-defined questions, and uploads required documents. Drafts can be saved and resumed.
6. On submission, the server rechecks the school, intake, vacancy, opening count and required fields/documents. The applicant receives a status/timeline record and can monitor multiple school applications from `/apply/applications`.
7. The applicant may withdraw while the status permits it. An application returned for more information becomes editable again and can be resubmitted.

### School staff

1. An authorized school administrator enables directory visibility and configures an intake, campuses, vacancies and form versions in `/school-admin/admissions/configuration`.
2. The administrator publishes the vacancy and its form version. The opportunity then appears publicly when all publication, availability, tenant and date conditions are met.
3. Staff review applications under `/school-admin/admissions/applications`, inspect private documents, add internal notes, request information, and set review decisions.
4. Approving an application reserves one place. Enrollment is completed separately with the Admit action; this creates/reuses the existing learner and parent records and links them back to the application.

## Frontend map

| Area | Entry point | Responsibilities |
|---|---|---|
| Public applicant portal | `frontend/src/pages/applicant/AdmissionPortal.jsx` | Directory, school detail, sign-in, applicant application list, draft form, documents and status timeline. One route component selects the appropriate screen based on the `/apply` path. |
| Applicant API client | `frontend/src/services/applicantPortalService.js` | Calls admissions endpoints using applicant-token auth; stores and clears the applicant session independently from staff JWT state. |
| Applicant styles | `frontend/src/pages/applicant/AdmissionPortal.css` | Portal layout and responsive applicant-facing styles. |
| School configuration | `frontend/src/pages/school-admin/AdmissionConfiguration.jsx` | Directory toggle, intake setup, vacancy setup, campuses, eligibility/form definition and publication controls. |
| School review | `frontend/src/pages/school-admin/AdmissionManagement.jsx` | Search/filter/review, document download/review, decisions and admit workflow. |
| Route registration | `frontend/src/App.jsx` | `/apply/*` is public; school routes are inside the authenticated school-admin layout and feature gate. |

The portal uses the existing Apex Hub React, React Router, React Query, Axios and design tokens. Avoid adding a separate SPA or a parallel UI kit. When adding applicant pages, preserve the independent applicant session behavior; the ordinary `services/api.js` client is designed around staff JWT tokens.

## Backend map

| File | Main responsibility |
|---|---|
| `backend/apps/admissions/models.py` | Applicant account/session/OTP, intake, versioned form, vacancy, application, documents and event/audit records. |
| `backend/apps/admissions/applicant_auth.py` | Email OTP issuance/verification, applicant bearer authentication and permission class. |
| `backend/apps/admissions/portal_views.py` | Public school discovery, applicant-owned application endpoints, private documents, intake/form management and directory configuration. |
| `backend/apps/admissions/views.py` | Staff vacancy/application viewsets, decisions, admission actions, public legacy vacancy endpoints and staff document operations. |
| `backend/apps/admissions/serializers.py` | Public/detail/input serializers and definition validation at the API boundary. |
| `backend/apps/admissions/services.py` | Admission definition and application validation; creates/reuses the existing Student and Parent records on enrollment. |
| `backend/apps/admissions/urls.py` | Admissions endpoint registration. The project includes it under `/api/v1/admissions/`. |

## Data model and relationships

```text
Tenant (existing school)
  ├─ Campus (existing, multiple)
  ├─ AcademicYear (existing)
  ├─ AdmissionIntake (tenant + academic year; intake may target campuses)
  │    └─ AdmissionVacancy (tenant; optionally references intake/class/year;
  │         may target campuses; tracks openings, reservations, fills)
  │          └─ AdmissionFormVersion (tenant + vacancy; immutable after publish)
  └─ AdmissionApplication (tenant + applicant + vacancy + intake + form version;
       optional campus; JSON answers; status; optional Student and admitted Class)
         ├─ ApplicationDocument (tenant + application; private stored file)
         └─ ApplicationEvent (tenant + application; applicant-visible or staff-only)

ApplicantAccount (platform-level, unique normalized email)
  ├─ ApplicantVerificationCode (hashed OTP, expiry, attempts, consume time)
  ├─ ApplicantSession (hashed opaque token, expiry, revocation)
  └─ AdmissionApplication (may span multiple school tenants)

AdmissionApplication ──optional link──> existing Student
Student ──existing relationship──> Parent
```

Most admissions domain records inherit `BaseModel`, providing the normal tenant ownership, audit timestamps/users, soft deletion and tenant-aware manager conventions. Applicant identity and sessions are deliberately platform-level: the verified guardian can manage applications across schools, but every application and file still has a single owning tenant. Do not add tenant switching to an applicant session or trust a tenant ID supplied by an applicant.

### Important uniqueness and lifecycle facts

- Applicant email is normalized to lowercase and unique on `ApplicantAccount`.
- Applicant session and Google identity/OAuth state material is stored as a hash; raw applicant session tokens and one-time codes are not stored as plaintext.
- Form version uniqueness is `(tenant, vacancy, version)`. Published versions are not edited in place. Create and publish a new version for changed criteria.
- Application uniqueness is not enforced by a single database unique constraint. Draft/resubmission handling checks existing active applications for the applicant + vacancy + campus; submit also flags likely duplicate learner submissions for the same tenant/intake/name/date-of-birth. Review the code before changing duplicate policy.
- Documents are stored below `PRIVATE_MEDIA_ROOT` using a generated server-side path. A public media URL is not an authorization mechanism and must not be added for these files.
- `ApplicationEvent.visibility` distinguishes applicant-visible decision/timeline messages from staff-only notes. Do not return staff-only events in an applicant serializer.

## Public school visibility and campuses

The public directory deliberately exposes a narrow profile: school name, tagline, city/country/address, website, logo, active campus names/locations and public opportunity details. It does not expose arbitrary tenant settings or internal user records.

A tenant is discoverable only when all of these apply:

- Tenant status is active, verified and not suspended.
- `admissions_directory_enabled` is true.
- The tenant has the `admission_vacancies` feature.
- At least one active, published vacancy has an open intake, remaining capacity, a future/unset deadline and a currently published form version.

Directory search accepts `search`, `city` and `country`, with bounded query lengths and result caps in `PublicSchoolDirectoryView`. A school may have multiple campuses. Campus selection is resolved from active vacancy campuses, falling back to active intake campuses, then active tenant campuses. If only one campus is available it is selected automatically; if multiple are available, the applicant must choose one. The server validates that the chosen campus is within the eligible set.

## Dynamic application form

The current form is declarative JSON, not executable code and not a general-purpose rules engine.

Supported custom field types: `text`, `email`, `phone`, `number`, `date`, `textarea`, `select`, `checkbox`. Custom field keys must be unique, simple identifiers and cannot replace reserved built-in fields. A form can define at most 30 custom questions and 12 document categories; select options and labels are bounded. Current structured eligibility rules are limited to `minimum_age`, `maximum_age` and `previous_school_required`.

Built-in applicant fields include learner names, date of birth, gender, contact/address, parent/guardian name and phone/relationship, entry grade and previous school. Submission validation checks required values, grade eligibility, age rules, custom answers and required document categories. Both the frontend and server validate; backend validation is authoritative.

To extend the schema:

1. Add/adjust accepted schema keys and validation in `services.py::validate_form_definition` and application validation in `validate_application_payload`.
2. Update `AdmissionFormVersionSerializer` to route all configuration through that validator.
3. Update configuration UI and `FormField` rendering in `AdmissionConfiguration.jsx` / `AdmissionPortal.jsx`.
4. Update applicant draft input validation/serialization and test old and new form versions.
5. Preserve reserved field protections, limits, deterministic rendering and immutable published versions.

Do not put arbitrary Python, JavaScript, expressions, or SQL in the form definition. If rules become more complex, introduce an explicit, typed and versioned rule vocabulary with server-side evaluation rather than interpreting administrator-supplied code.

## Applicant identity, email codes and session behavior

`ApplicantAccount` is not `accounts.User`. The email code flow avoids issuing a school role or a staff JWT:

- Code request validates and normalizes the email, throttles by IP in DRF and by email in cache, caps hourly attempts, expires in 10 minutes and stores a password hash.
- The same response is returned whether or not an applicant record already existed, to reduce account enumeration.
- Verification has a bounded attempt count, consumes a code transactionally, marks the account verified and issues a random opaque token. The database stores the token SHA-256 digest only.
- Applicant sessions last 14 days and may be explicitly revoked on logout. Expired/revoked tokens require a new email code.
- Applicant APIs use `Authorization: Applicant <opaque-token>` via `ApplicantTokenAuthentication`, not `Authorization: Bearer`.

Email delivery is through the shared `EmailService` integration. The feature does not create access to Gmail, nor does it attach an applicant account to school staff merely because an email matches.

## API reference

All paths below are relative to `/api/v1/admissions/` unless an item is explicitly identified as a router action. Applicant endpoints require `Authorization: Applicant <token>` except public discovery and code request/verification. Staff endpoints use the existing Apex Hub bearer JWT, active tenant context, role/feature permissions and tenant-scoped querysets.

### Public discovery

| Method | Path | Purpose |
|---|---|---|
| GET | `public/schools/?search=&city=&country=` | Search eligible schools and opportunities. |
| GET | `public/schools/{slug}/` | Retrieve one public school profile and current opportunities. |
| GET | `public/vacancies/` | Existing public vacancy listing. |
| GET | `portal/vacancies/` | Vacancy list for an authenticated school portal context. |

### Applicant auth and applications

| Method | Path | Purpose |
|---|---|---|
| POST | `applicant-auth/request-code/` | Request a sign-in OTP; body `{email}`. |
| POST | `applicant-auth/verify-code/` | Verify `{email, code}` and receive `{token, expires_at, email}`. |
| POST | `applicant-auth/logout/` | Revoke current applicant session. |
| GET | `applicant/me/` | Return current verified applicant email. |
| GET / POST | `applicant/applications/` | List owned applications / create or resume a draft from `{vacancy, campus?}`. |
| GET / PATCH | `applicant/applications/{uuid}/` | Read an owned application / edit only allowed fields while draft or information-requested. |
| POST | `applicant/applications/{uuid}/submit/` | Validate and submit the application. |
| POST | `applicant/applications/{uuid}/withdraw/` | Withdraw when the current status permits. |
| POST | `applicant/applications/{uuid}/documents/` | Multipart upload `{category, file}`. |
| DELETE | `applicant/documents/{uuid}/` | Remove an owned document while the application is a draft. |
| GET | `applicant/documents/{uuid}/download/` | Download an owned private document. |

### School configuration and review

| Method | Path | Purpose / access |
|---|---|---|
| GET / PATCH | `configuration/` | Directory visibility and school configuration; school administrator + active tenant + admissions feature. |
| Router CRUD | `intakes/` | Create/update/list tenant-scoped admission periods. |
| Router CRUD | `vacancies/` | Create/update/publish tenant-scoped admission opportunities. |
| Router CRUD + actions | `form-versions/` | Create draft versions; `/{id}/publish/` and `/{id}/retire/`. Published versions are immutable. |
| Router CRUD + actions | `applications/` | Staff application list/detail/update and `/{id}/decide/`, `/{id}/reject/`, `/{id}/admit/`. Drafts are excluded from the normal staff list. |
| Router list | `admitted/` | Read-only admitted-application listing behind the `admitted_students` feature. |
| GET / PATCH | `applications/{application}/documents/{document}/download/` or `/review/` | Staff download/review for a document belonging to an application in the current tenant. Review status is accepted/rejected. |

Use the DRF schema endpoint and `backend/apps/admissions/urls.py` as the authoritative source for exact router-generated paths and HTTP methods. Preserve response envelope conventions (`success`, `data`, and user-safe `message`).

## State transitions and enrollment

Current application statuses include `draft`, `pending`, `under_review`, `info_requested`, `approved`, `rejected`, `waitlisted`, `admitted` and `withdrawn`.

- Applicant-created applications start in `draft`.
- Submission validates current availability and completeness, records `submitted_at`, application date, duplicate flag and an applicant-visible event, then changes status to `pending`.
- School decisions are explicit actions: `under_review`, `info_requested`, `approved`, `rejected` or `waitlisted`. `info_requested` requires a public message. Internal notes are stored as staff-visible events; applicant messages are separately visible events.
- Approval reserves vacancy capacity under a row lock. Moving away from approved releases the reservation. Submission and decision paths lock the relevant application/vacancy rows to serialize capacity-sensitive operations.
- Enrollment is a separate staff action. Direct status edits to `admitted` are rejected; use `admit` so the student-service transaction runs.
- `services.py::admit_application` links the resulting Student to the application and reuses existing learner/parent data where its matching rules permit. Tenant and class membership are validated before creation. Review this service before changing existing student/parent duplicate handling.
- The application and timeline are updated only after the admission operation succeeds. Applicant-facing enrollment events include the resulting admission number.

Email decisions use the shared `EmailService` inside `transaction.on_commit`, so a notification failure does not roll back a valid decision. The email body is applicant-facing; keep internal notes out of it.

## File security and reliability

- Accepted document file types are PDF, JPEG and PNG; the server checks extension plus signature/decodability, not just browser MIME type.
- Maximum upload size is `MAX_UPLOAD_SIZE_MB` (default 10 MB); at most five files are accepted per category.
- The file path is generated from tenant/application IDs and a random file name. Downloads are API-mediated and filter by applicant ownership or current staff tenant + application + document.
- Do not expose `PRIVATE_MEDIA_ROOT` through Django static/media public serving. Production storage should preserve private access semantics if migrated to object storage.
- Application submit and sensitive decision/capacity paths use database transactions and row locks. Do not remove locks while retaining capacity checks.
- Applicant email request returns a generic success message and swallows delivery errors into server logs. Logs must never include OTP plaintext, bearer tokens, or uploaded-file contents.

## Authorization review checklist

Before modifying an endpoint, verify each item:

1. Public data comes only from `_public_tenant` and `_school_public_payload`; do not serialize `Tenant` wholesale.
2. Applicant lookups filter by both application/document ID and `request.user` ownership; use the generic “not found” behavior for other applicants’ IDs.
3. Staff data uses `BaseModelViewSet` tenant filtering plus the intended role, active-tenant and admissions feature checks. Never trust a body/query tenant ID.
4. Campus, class, vacancy and intake relationships are validated against the parent tenant.
5. Draft mutability is status-limited; submitted content changes only after an explicit info request.
6. Staff-only `ApplicationEvent` data and internal notes never flow into applicant serializers.
7. Document reads remain private and authorization is checked before opening the file.

## Tests and change workflow

Tests live under `backend/tests/` and use the shared pytest fixtures. For admissions changes, locate existing tests with:

```bash
cd backend
python -m pytest -q -k admission
```

When changing the form or lifecycle, add coverage for tenant isolation, applicant ownership, campus eligibility, closed/expired opportunities, capacity races, duplicate detection, private document download, form version immutability, and the student-linking transaction. For the UI, verify `/apply` without staff auth and the school-admin role/feature guards.

Useful entry points when tracing a change:

- Public endpoint access: `backend/apps/admissions/urls.py` → `portal_views.py`.
- Applicant authentication: `applicant_auth.py` → `ApplicantTokenAuthentication` / `IsApplicant`.
- Form definition: `AdmissionFormVersionSerializer` → `services.py::validate_form_definition`.
- Application submission: `ApplicantApplicationSubmitView` → `validate_application_payload`.
- Staff review and enrollment: `views.py::AdmissionApplicationViewSet` → `services.py::admit_application`.
- Frontend flow: `pages/applicant/AdmissionPortal.jsx` + `services/applicantPortalService.js`.

## Current scope and extension boundaries

The current implementation includes school discovery, multi-campus opportunity selection, email-code applicant accounts, drafts, configurable questions/documents/basic eligibility, staff review/decisions, private documents and controlled learner enrollment. It does **not** currently provide a general visual rules engine, application-fee payment collection, automated seat allocation, an applicant response channel for arbitrary staff messages, or a rich in-portal school directory editor. Do not document or build assumptions around those capabilities as if they exist.

Keep future additions incremental: use existing tenant/campus/academic/student models; add migrations only for genuinely new persistent state; preserve form snapshots and applicant-token isolation; and keep admission approval distinct from student record creation.
