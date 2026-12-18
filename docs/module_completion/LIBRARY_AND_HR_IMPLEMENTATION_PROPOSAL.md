# Library and Human Resource Module Completion Proposal

**Status:** Discovery baseline with implementation completed in the current working tree; see implementation notes and verification below.
**Scope:** Library Management and Human Resource Management, plus the shared integrations required to operate them.  
**Repository reviewed:** Apex Hub Django REST backend and React frontend in this workspace.

## Executive summary

Apex Hub already has tenant-aware Library and HR apps, subscription feature keys, staff/student records, school role permissions, and starter dashboards. The work is therefore a completion and hardening effort, not a greenfield module build. The main gaps are operational APIs, durable workflow rules, object-level validation, copy-level library inventory, and user journeys that connect the existing records to day-to-day tasks.

The implementation should preserve the existing Django app boundaries, `BaseModel` tenant/audit/soft-delete conventions, `BaseModelViewSet` filtering, `RequiresFeature` plan and role gates, existing `Student` and `Staff` identities, and the current React Router, React Query, and module navigation patterns. Library charges will remain an explicitly recorded/reconciled school ledger unless an existing finance receipt flow is proven suitable; this work will not claim to process money. Existing payroll and staff attendance apps remain authoritative for those functions.

## Implementation status and extension guide

This document began as a discovery and design proposal. The implementation is now represented in the working tree, but the school PostgreSQL database was unavailable during this work, so migrations have not been applied to a live/local application database. Treat the migration files as pending until an operator applies them in the normal deployment process.

### Library module

- Schema and compatibility: `backend/apps/library/models.py`; additive migration `backend/apps/library/migrations/0003_bookcopyevent_booklocation_libraryacquisition_and_more.py`. Legacy book totals remain, while `BookCopy` introduces accession-level inventory. The migration backfills copies and attaches existing active loans deterministically; accession values are marked for physical-label verification. `LibraryPolicy` is one row per tenant by design.
- Business rules: `backend/apps/library/workflow.py` is the canonical issue, return, renew, reservation, fine and copy-state transition layer. Keep state transitions here so API actions cannot bypass locking, policy limits, or inventory reconciliation.
- API: `backend/apps/library/urls.py` registers books, copies, borrows, categories, suppliers, locations, reservations, fines, acquisitions and acquisition lines; workspace, policy and reports are explicit routes. `backend/apps/library/views.py` contains tenant/feature-gated viewsets and workflow actions; serializers validate tenant-bound relations in `serializers.py`.
- Frontend and navigation: `frontend/src/config/schoolModules.js`, `schoolAdminRoutes.jsx`, `entityRegistryExtras.jsx`, and `services/moduleService.js` connect fallback navigation, routes, form metadata and API actions. `frontend/src/pages/school-admin/LibrarySubmodule.jsx` reuses the shared entity-list experience. The API-generated sidebar is defined separately in `backend/apps/subscriptions/module_registry.py`; keep the two registries synchronized when adding visible entries.
- Reporting: `backend/apps/library/reports.py` builds report data; `report_views.py` validates report type and date range. Supported report groups are circulation, overdue, fines, inventory and reservations.

### Human Resources module

- Schema: `backend/apps/hr/models.py`; additive migration `backend/apps/hr/migrations/0004_employmenthistory_leavebalance_and_more.py`. Existing `Staff`, `Department`, `Leave` string types and payroll remain authoritative. Added employment history and annual leave balances complement those records; they do not replace staff or payroll identities.
- Lifecycle and balances: `backend/apps/hr/workflow.py` owns leave submission/review transitions and balance updates. `backend/apps/staff/services.py` records onboarding and selected staff changes in employment history. Keep future history writes in the staff service transaction boundary.
- API: `backend/apps/hr/urls.py` exposes leave types, positions, contracts, discipline, documents, qualifications, work schedules, balances, employment history and performance reviews, plus approval queue, bulk workflow, analytics, workspace and reports. `views.py` and `serializers.py` enforce tenant-bound relationships and restrict sensitive salary fields.
- Frontend: HR screens are registered through shared service and entity configuration in `frontend/src/services/moduleService.js` and `frontend/src/config/entityRegistryExtras.jsx`, with navigation in `schoolModules.js`. Follow existing school dashboard routing and shared form/list patterns.
- Privacy limits: staff documents expose metadata through these CRUD surfaces; secure file upload/download access must continue to use the existing protected file pipeline. A document record must not be treated as proof that a file is safely accessible.

### Database rollout and known baseline

The new library migration depends on additive student and tenant migrations generated from model drift already present in those apps. Those migration files are included because they provide the state and tenant/campus fields needed by the new schema; review their operations before applying. A whole-project `makemigrations --check` also reported unrelated pre-existing migration drift in other apps. Do not create or apply unrelated schema changes as part of this module rollout. Run migration checks and inspect the generated plan against the target environment before deployment.

### Verification performed

- Django system check: passed (`manage.py check`).
- Focused backend workflow/RBAC tests: passed (24 tests across HR workflows/RBAC and Library workflows/RBAC).
- Frontend production build: passed. Vite reports the existing main bundle exceeds its 500 kB advisory threshold.
- Targeted ESLint: 0 errors; existing unused-import warnings remain in touched shared files.
- Database migration application/status: not verified because PostgreSQL at the configured local endpoint timed out. No schema or seed data was written to that database.

### Safe continuation checklist

1. Back up the target database and review `showmigrations`/`migrate --plan` in the intended environment.
2. Apply the four relevant additive migration files in dependency order, after confirming the student and tenant drift changes are intended for that environment.
3. Verify backfilled book copy counts and active-borrow links against physical inventory; correct accession labels before relying on scan-based workflows.
4. Confirm subscription feature entitlements and role permissions for Library and HR in the target tenant; feature availability does not imply that every role has write access.
5. Perform an administrator walkthrough for acquisition, copy issue/return, fine reconciliation, leave approval/balances, protected staff fields and audit history.
6. Run the focused suites and frontend build after migrations, then run the project’s broader checks in CI.

## 1. Existing system assessment

### Verified architecture

- Backend: Django with Django REST Framework; apps are separated under `backend/apps/`. App registration and API roots are in `backend/apex_hub/settings.py` and `backend/apex_hub/urls.py`.
- Shared records: `apps.core.models.BaseModel` provides UUID IDs, nullable tenant ownership, created/updated users and timestamps, soft-delete state, and a tenant-aware manager. `TenantFilterMixin`/`BaseModelViewSet` provide tenant filtering, audit fields, soft delete, and optional feature checks (`backend/apps/core/mixins.py`, `backend/apps/core/views.py`).
- Authorization: `RequiresFeature` enforces subscription entitlement and role feature grants in `backend/apps/core/permissions.py`; role/feature mappings live in `backend/apps/tenants/role_feature_defaults.py` and `role_permissions.py`. `TenantActivePermission` also enforces school status/subscription conditions.
- SaaS configuration: module definitions are represented in `backend/apps/subscriptions/module_registry.py`, the feature catalog at `backend/apps/subscriptions/data/feature_catalog.json`, and the frontend module/route metadata in `frontend/src/config/schoolModules.js`, `featureRoutes.js`, and `schoolAdminRoutes.js`. Library and HR feature keys already exist and are configurable through the shared plan system.
- Frontend: React/Vite, React Router lazy routes, React Query, shared page headers/tables/forms, `FeatureGate`, and the school admin layout. Relevant entry points include `frontend/src/App.jsx`, `frontend/src/pages/school-admin/Library.jsx`, `LibrarianWorkspace.jsx`, `HR.jsx`, `HRRoleWorkspace.jsx`, `HRStaffs.jsx`, and report pages.
- Existing identities: `students.Student` and `staff.Staff` are the school records to reuse. Staff onboarding/account association is handled by `apps.staff.services`; student and staff records are tenant-aware. Existing attendance and payroll apps are registered separately and must not be duplicated.

### Library: current implementation and gaps

`backend/apps/library/models.py` contains `Book`, `BorrowRecord`, `BookCategory`, `BookSupplier`, `BookReservation`, and `LibraryFine`. Circulation service functions exist in `workflow.py`, including issue, return, renew, reserve, fulfill, and fine status transitions. Workspace and report builders exist in `workspaces.py` and `reports.py`.

The exposed routes in `backend/apps/library/urls.py` currently register only books and borrows plus workspace and reports. The viewsets use generic serializers and do not yet expose the workflow functions as controlled API actions. Book copies are aggregate counters rather than individually tracked assets. Configuration, reservations, categories, suppliers, acquisitions, inventory reconciliation, and borrower self-service are not exposed as complete workflows. Fine rate and loan rules are constants rather than school configuration. Current report builders do not cover every displayed report type, and the circulation report's staff borrower formatting needs correction.

### HR: current implementation and gaps

`backend/apps/hr/models.py` contains leave types, positions, contracts, discipline records, documents, qualifications, work schedules, leave requests, and performance reviews. Leave approval/rejection/bulk actions and performance submission exist in `workflow.py`; dashboards and report builders exist in `workspaces.py` and `reports.py`.

The HR API currently exposes only leave and performance review viewsets, analytics, workspace, and reports (`backend/apps/hr/urls.py`). Several persisted HR models have no CRUD API or dedicated route. The current generic serializers do not establish all cross-record tenant checks or immutable workflow transitions. Leave type is a fixed string field on `Leave`, while `LeaveType` is a separate configuration model; this legacy shape must be preserved for compatibility and mapped by code rather than replaced destructively. `Position` references the existing academic `Department`, and this proposal reuses that tenant-scoped organization record rather than creating a competing department table. `Staff` remains the employment identity; account access remains the existing `Staff.user`/onboarding and school-role flow.

### Architectural constraints

- Do not replace the plan entitlement system or duplicate module flags. Ensure catalog, registry, role defaults, navigation, and route gates stay synchronized where added features require new permission keys.
- Treat every record relationship as tenant-bound, including related book, copy, student, staff, department, reviewer, and approver IDs. A UUID is not authorization.
- Preserve existing book aggregate fields and leave string values through a compatibility migration. Backfill new copy records from current quantities and active loans; do not drop legacy data.
- Avoid representing fine payment as a gateway transaction. A librarian may record a school-received offline payment with the external school receipt reference; actual fee collection/settlement remains in Finance where an existing supported integration is available.
- Payroll calculation and disbursement already belong to the separate payroll/finance surface. HR may manage employment compensation history behind restricted permissions, but may not suggest that salary was processed unless the existing payroll workflow confirms it.
- Recruitment pipelines, external job applications, broad staff self-service, and performance tooling are not currently established as complete workflows. Extend only with explicit data ownership and access rules; do not expose sensitive employee records through generic staff endpoints.

## 2. Proposed functional architecture

### Library journey

1. A school administrator enables the existing Library feature on its plan and grants role features through existing Permission Settings.
2. An authorized librarian configures circulation policy and creates categories, suppliers, locations, titles, and individual accessioned copies.
3. The librarian searches the catalogue, selects a student/staff borrower from the existing tenant's records, and issues an available copy. The server checks entitlements, role write permission, tenant ownership, borrower eligibility, copy state, and policy limits in one database transaction.
4. Return, renewal, reservation, reservation fulfillment, loss/damage, fine adjustment/waiver, and payment recording use explicit state-transition actions with audit history.
5. Staff use operational queues and filtered reports. Borrower self-service can be added only under existing authenticated student/staff routes, showing only the signed-in user's own library records.

### HR journey

1. Authorized HR users reuse existing tenant departments, staff records, and portal accounts; configuration adds HR positions, leave types/policies, work schedules, and document categories without creating a parallel identity system.
2. HR records contracts, qualifications, employment history, authorized documents, and restricted discipline records against the existing staff record.
3. An employee requests leave for valid dates. The server validates tenant membership, overlap, policy dates and configured limits, then records a pending request. An authorized reviewer approves/rejects it; balances and audit metadata update transactionally where the configured policy supports balance tracking.
4. Staff role assignment stays within the existing account-management services and explicit school-scoped role choices. Offboarding changes staff/account access state through existing procedures and retains employment history.
5. HR analytics and exports are permission-gated, tenant-filtered, and avoid exposing confidential values to supervisors without the relevant features.

### Role-permission baseline

| Role | Library | HR |
|---|---|---|
| Superadmin | Platform entitlement/plan administration only; no implicit school operational browsing | Same |
| School Admin | Configure and administer tenant Library according to existing admin rules | Administer HR module; sensitive discipline/salary data should retain explicit authorization |
| Librarian | Catalog, circulation, returns, reservations and permitted fine operations | No HR access unless separately granted |
| HR Manager | No Library access unless separately granted | Staff lifecycle, leave administration, HR configuration and permitted reports |
| Supervisor / department head | Only delegated team and approval operations granted by role feature permissions | Same, without salary/discipline/document access by default |
| Staff / student | No administrative API access; optional self-service endpoints return only own records | Staff-only self-service where an existing signed-in identity is linked |

For every mutating operation, API authorization is required in addition to frontend route gates. Existing feature-level read/write permissions remain authoritative; new action endpoints must use the appropriate feature key (`returns`, `library_fines`, `leave_requests`, etc.).

## 3. Proposed database and integration model

Use `BaseModel` for new school-owned records so tenant ownership, audit stamps, UUID IDs, and soft deletion match the existing schema.

```text
Tenant
 ├─ LibraryPolicy (one active configuration per school)
 ├─ BookCategory / BookSupplier / BookLocation
 ├─ Book (bibliographic title; existing model retained)
 │   └─ BookCopy (one accessioned physical/digital copy)
 │       └─ BorrowRecord (existing circulation history; copy FK added nullable/backfilled)
 ├─ BookReservation → Book + Student OR Staff (exactly one borrower)
 ├─ LibraryFine → BorrowRecord + Student OR Staff
 ├─ Acquisition → Supplier + received BookCopies
 └─ InventorySession → per-copy verification / audited adjustment

Tenant
 ├─ academics.Department (existing shared school organization record)
 ├─ hr.Position → Department
 ├─ staff.Staff (existing employee identity, optionally linked to accounts.User)
 │   ├─ StaffContract / StaffQualification / StaffDocument / StaffDiscipline
 │   ├─ WorkSchedule / Leave / PerformanceReview
 │   └─ attendance records (existing attendance app; read/integrate, do not duplicate)
 └─ LeaveType / HR policy settings / auditable leave balance adjustments
```

Constraints and indexes: tenant-scoped accession number uniqueness; tenant-scoped category/location codes; one configuration row per tenant; valid borrower XOR (student or staff); copy and related title must share tenant; related borrower, reviewer, and staff records must share tenant; date and amount checks; indexes for tenant/status/date, title/author/ISBN, accession, due date, staff/leave dates, and contract expiries. Critical workflow writes lock the relevant copy, loan, leave request, or balance row and run inside `transaction.atomic`.

Migration strategy: additive migrations; preserve old aggregate `Book.total_copies`/`available_copies`, backfill per-copy inventory and attach active loans where unambiguous, surface ambiguous legacy circulation in an administrative reconciliation report, then keep legacy counters synchronized during a compatibility period. Never delete old records or infer payments.

## 4. Proposed backend API and authorization

Keep the established `/api/v1/<app>/` namespace and DRF router conventions.

| Group | Operations | Auth and gate |
|---|---|---|
| Library settings | Read/update policy, categories, locations, suppliers | Authenticated active tenant; library feature and per-feature read/write grants |
| Catalog | Search/list/create/update/archive titles and copies; filters, pagination | Tenant-filtered; catalog feature; related IDs validated in tenant |
| Circulation | Issue, return, renew, mark lost/damaged, copy status history | Dedicated actions; borrowing/returns features and write grants; row locks and atomic updates |
| Reservations/fines | Create/cancel/fulfill/expire holds; adjust/waive/record referenced payment | Reservation/fine feature actions; no external payments claimed |
| Acquisition/inventory | Receive donations/purchases, inventory sessions and adjustments | Feature permissions; acquisition and adjustment audit records |
| Library reports | Filtered JSON/CSV reports by period, type and status | Library report read grant; paginated/streamable export |
| HR configuration | Leave types/policies, positions, schedules and policy settings | HR feature-level grants; reuse tenant Departments |
| HR records | Staff-linked contracts, qualifications, controlled documents, discipline | Per-feature and tenant access; sensitive fields excluded from ordinary list serializers |
| Leave/reviews | Self request, manager approval/rejection, withdraw, review create/submit/acknowledge | Existing workflow feature keys; owner and role checks; transition validation |
| HR reports | Staff distribution, leave, contract expiry, training/review summaries | Report/analytics read permissions; exclude salary/discipline details absent explicit grant |
| Integrations | Staff account linking/offboarding, attendance reference, notifications | Existing staff/account, attendance, and communication services only |

Errors use existing DRF exception formatting; expected business conflicts return validation/conflict responses, and internal errors must not reveal database details. Querysets must be tenant-filtered before object lookup. CSV responses follow `apps.core.exports` conventions.

## 5. Frontend routes and interactions

Reuse `FeatureGate`, `PermissionGate`, `DataTable`, `PageHeader`, `ModuleEmptyState`, shared form components, `usePermissions`, and React Query invalidation patterns.

- Library: workspace/dashboard; catalogue title list/detail and copy actions; configuration; category/location/supplier pages; issue/return desk; reservation queue; fine ledger with reason/receipt reference; acquisition and inventory views; report filters/export. Borrower self-service must use existing identity-bound routes and have no arbitrary borrower selector.
- HR: existing staff directory/profile is retained; add HR configuration pages, contract/history, documents/qualifications, leave request and approval queues, schedules, reviews, and reports. Sensitive actions/fields display only with the matching permission; do not expand generic Staff editing to expose discipline or compensation.
- Navigation and subscription configuration: preserve the existing catalog/registry and `renderModuleHubRoutes` pattern. Child links must be shown only when the existing feature entitlements and role grants allow them.

## 6. Security and reliability

- Enforce subscription entitlement, tenant active status, role feature read/write grants, object-level ownership, and sensitivity restrictions on the server.
- Use tenant-scoped related-object validation; explicit querysets; serializer allowlists; no client-controlled tenant/audit/status/payment fields.
- Keep HR documents private. Use existing private media storage only after confirming serving paths; otherwise omit document download endpoints until private delivery can be guaranteed. Validate size/type and authorize every download.
- Prevent races with database row locks and unique constraints; preserve compatibility for legacy aggregate counts; idempotency/conflict checks protect duplicate requests.
- Notifications are best-effort and must not roll back valid workflow state; log dispatch failures without exposing sensitive contents.
- Add audit metadata/reasons for decisions, adjustments, waivers, employment state changes, and sensitive record access. Keep historical contracts/reviews/loans immutable after finalization except through explicit corrective actions.
- Error states preserve valid drafts, return actionable validation messages, and avoid leaking another tenant's object existence.

## 7. Prioritized implementation and testing roadmap

1. **Foundations and migration safety:** permission map/catalog consistency, policy/config models, copy-level catalog additive migration and deterministic backfill. Test schema drift and legacy data conservation.
2. **Library operating core:** catalog/copies, category/location/supplier CRUD, search, transactional issue/return/renew and tenant-bound borrowers. Test role gates, duplicate/parallel issues and cross-tenant IDs.
3. **Library operations:** reservation queue, overdue/fines, audited adjustments, acquisition and inventory reconciliation, accurate reports/exports. Validate no false payment claims and counter reconciliation.
4. **HR operational foundation:** expose tenant-scoped HR model APIs, add serializer validation and feature-action permissions, reuse Staff/Department/User. Test sensitive-field access and cross-tenant relationships.
5. **HR workflows:** configurable leave policy and validated request/approval/withdrawal, contracts/history, qualifications/documents, reviews, schedules. Test conflicts, audit history and permission changes.
6. **Frontend workflows:** turn existing module hubs into working catalog/circulation and HR journeys, adding configuration and reports with native Apex components and responsive empty/loading/error states.
7. **Quality and deployment:** migration checks, all existing regression suites, API/security workflow tests, frontend lint/build, data reconciliation checks, and documentation/user guidance.

The user requested full completion; roadmap order does not reduce scope. Features that cannot be safely made truthful within current architecture—such as payment gateway settlement, a new payroll engine, and private HR document serving if storage is publicly served—must remain explicitly deferred until their platform integration requirements are verified.

## 8. Assumptions and unresolved constraints

- Plan entitlements for both modules are already modeled; production plan assignments remain controlled by the existing platform plan system.
- School-specific business policy is configurable; this implementation must not encode labor-law leave entitlements as universal defaults.
- Departments are intentionally shared with academics because `hr.Position` already references `academics.Department`.
- HR staff members without a portal account remain valid employees; linking or provisioning an account must use the existing staff onboarding/account workflows.
- Existing finance/payroll and staff-attendance services are authoritative. Their exact transactional APIs and data-retention semantics must be verified before adding write integrations.
- Legacy circulation rows may not identify which individual copy was issued; ambiguous rows require reconciliation rather than fabricated copy attribution.
- Production object storage/private-media configuration must be checked before enabling HR document download.

## 9. Decisions

1. Preserve current app boundaries and extend `apps.library` and `apps.hr`.
2. Add copy-level Library inventory while retaining title-level Book compatibility fields during transition.
3. Do not add a duplicate student, employee, department, role, permission, subscription, attendance, or payroll system.
4. Treat staff/student borrowers and employees as tenant-bound references to existing records.
5. Keep manual fine settlement explicitly recorded with school receipt evidence; leave online financial processing to Finance.
6. Make any payroll computation, recruitment candidate portal, or public document hosting change only after the existing domain integration can safely support it.
