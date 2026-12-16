# Apex Hub System Error Report

**Date:** 2026-12-10  
**Scope:** Complete workspace, backend configuration, frontend compilation, backend tests, migrations, and dependencies

## Executive Summary

The system passed core static configuration and compilation checks:

- VS Code/Pylance workspace diagnostics: **No errors found**
- Django system check: **Passed**
- Frontend production build: **Passed**
- Blocking frontend ESLint check: **Passed**
- Backend test suite: **499 passed, 4 failed, 33 setup errors**

The remaining findings are concentrated in feature catalog completeness, role/permission configuration, migration drift, and one academic workflow permission failure.

## 1. Backend Test Results

The complete backend test suite collected 536 tests.

### Summary

- Passed: 499
- Failed: 4
- Setup errors: 33
- Exit status: Failed

### 1.1 Academic Workflow Failure

**Test:** `tests/test_academic_workflows_api.py::TestWorkflowBulkAPI::test_dos_bulk_publish_draft_assessments`

**Observed behavior:**

- Expected HTTP status: `200`
- Received HTTP status: `403 Forbidden`

**Affected endpoint:**

- `POST /api/v1/examinations/workflow/bulk/`

**Current assessment:**

This is a permissions or role-feature authorization mismatch. The Director of Studies bulk publishing workflow is failing authorization despite reaching the endpoint.

### 1.2 Hostel Role and Feature Configuration Failures

**Affected test:** `tests/test_hostel_rbac.py`

Hostel plan setup rejected these feature keys:

- `hostel_discipline`
- `hostel_fees`
- `hostel_inventory`
- `hostel_maintenance`
- `hostel_manager_workspace`
- `hostel_reports`
- `hostel_visitors`

The role default permission lookup also returned no permissions for:

- `hostel_manager_workspace`

**Impact:**

- Hostel plan fixtures cannot be initialized.
- Hostel workspace and report tests cannot run.
- Hostel workflows, scoping, visitor, maintenance, fee, and discipline permissions may be absent or inconsistent.

### 1.3 HR Role and Feature Configuration Failures

**Affected tests:**

- `tests/test_hr_rbac.py`
- `tests/test_hr_workflows_api.py`

HR plan setup rejected these feature keys:

- `hr_analytics`
- `hr_manager_workspace`
- `hr_reports`
- `staff_contracts`
- `staff_discipline`
- `staff_documents`
- `staff_qualifications`
- `work_schedules`

The role default permission lookup returned no permissions for:

- `hr_manager_workspace`

**Impact:**

- HR plan fixtures cannot be initialized.
- HR workspace, reports, analytics, leave, review, and role permission tests fail at setup or authorization.

### 1.4 Library Role and Feature Configuration Failures

**Affected tests:**

- `tests/test_library_rbac.py`
- `tests/test_library_workflows_api.py`

Library plan setup rejected these feature keys:

- `book_suppliers`
- `librarian_workspace`
- `library_reports`

The role default permission lookup also did not return the expected `borrowing` write permission.

**Impact:**

- Library plan fixtures cannot be initialized.
- Workspace, report, circulation, reservation, and fine workflow tests cannot run correctly.

## 2. Feature Catalog Findings

The application source references numerous feature keys that are not active or not present in the feature seeding/catalog path.

Observed areas include:

- Hostel module subfeatures
- HR module subfeatures
- Library module subfeatures

The feature assignment service rejects unknown or inactive feature keys. This is the primary setup failure for the Hostel, HR, and Library test groups.

### Required correction

1. Audit `backend/apps/subscriptions/data/feature_catalog.json`.
2. Reconcile every feature key used by:
   - Role feature defaults
   - Role permission mappings
   - Module workspace builders
   - Report views
   - Workflow views
   - Frontend navigation
3. Seed missing features as active feature records.
4. Remove or clearly deprecate feature keys no longer supported.

## 3. Migration Drift

`python manage.py makemigrations --check --dry-run` reported model state changes that do not yet have matching migrations.

### Apps with migration drift

- `accounts`
- `hostel`
- `hr`
- `platform`
- `students`
- `subscriptions`
- `tenants`
- `academics`
- `attendance`
- `communication`
- `examinations`
- `finance`

### Notable migration changes

The check proposes changes including:

- Index renames and index additions
- Altered model choices and field definitions
- Removal of legacy `deleted_at` fields
- Removal of several HR fields and models
- Hostel allocation field removals
- Altered accounting, report-card, promotion, payment, and tenant fields

### HR migration concern

The proposed HR migration deletes:

- `LeaveType`
- `Position`
- `StaffContract`
- `StaffDiscipline`
- `StaffDocument`
- `StaffQualification`
- `WorkSchedule`

It also removes associated fields and foreign keys.

Before generating and applying migrations:

1. Confirm these models and fields are intentionally retired.
2. Check application code and database records for remaining dependencies.
3. Add data migrations if existing records must be preserved or transformed.
4. Review the proposed migration carefully rather than generating and applying it as an unreviewed batch.

## 4. Django Configuration

`python manage.py check` completed successfully.

Result:

- 0 system check issues

No current URL, model, import, or framework configuration errors were detected at Django system-check level.

## 5. Frontend Validation

### 5.1 Production build

The frontend production build passed.

- Vite: 781 modules transformed
- Build completed successfully
- No blocking JavaScript or JSX compilation failures detected

### 5.2 Blocking ESLint scan

The errors-only ESLint scan passed:

```text
npx eslint src vite.config.js eslint.config.js --quiet
```

No blocking undefined-symbol, syntax, or JSX lint errors remain in the scanned source.

### 5.3 Build warnings

#### SweetAlert chunk warning

SweetAlert is imported both statically and dynamically:

- `src/utils/notify.jsx`
- `src/pages/shared/ProfileWorkspace.jsx`

This is not currently a build failure, but it can prevent optimal chunk separation.

#### Bundle size warning

The generated main JavaScript bundle is approximately 1.54 MB before gzip, or approximately 405 KB gzip.

Recommended cleanup:

- Use route-level lazy loading for larger page modules.
- Split chart, PDF, SweetAlert, and map dependencies into separate chunks.
- Use manual chunk configuration where appropriate.

### 5.4 Unused imports and variables

The full lint report contained numerous warnings for unused imports and variables, but only blocking errors were considered in the runtime/error audit.

These warnings should be cleaned in a separate maintenance pass because they can indicate stale code or incomplete refactoring.

## 6. Dependency Verification

The project backend virtual environment was checked for modules used by the application.

### Verified installed

- `django-environ`
- `reportlab`
- `webauthn`
- `openpyxl`
- `qrcode`
- `pytest`

### Verified absent

- `playwright`

No Playwright import or use was found in the backend or frontend. It is not currently required by the application source.

## 7. Workspace Diagnostics

Workspace/Pylance diagnostics returned no editor-level errors for the complete workspace.

This means no current open-file diagnostics were reported by the configured workspace analysis tools.

## 8. Strengths Observed

- Django system configuration passes.
- Frontend production compilation passes.
- Blocking frontend undefined-symbol scanning passes.
- 499 backend tests pass.
- Core dashboard, analytics, finance, and several tenant test areas are functioning.
- Migration and test failures are being surfaced explicitly rather than hidden by mock fallbacks.

## 9. Recommended Priority Actions

### Priority 1 — Restore Feature Catalog Integrity

Reconcile Hostel, HR, and Library feature keys across:

- Feature catalog JSON
- Database seed logic
- Role default permission definitions
- Role feature permissions
- Module registry
- Frontend navigation

### Priority 2 — Correct Role Permissions

Verify and correct default permissions for:

- HR Manager
- Hostel Manager
- Librarian
- Director of Studies bulk publishing permissions

### Priority 3 — Resolve the Director of Studies 403

Trace the authorization chain for:

- Bulk workflow view permissions
- Feature requirements
- Role permission defaults
- Tenant feature activation

Verify that the test environment grants the intended feature and write permissions.

### Priority 4 — Review Migration Drift

Do not create migrations blindly as a batch.

Review each app's generated migration proposal and:

- Confirm intentional model deletion or field retirement.
- Preserve existing data.
- Add data migration operations where needed.
- Apply migrations incrementally.

### Priority 5 — Clean Frontend Bundle

Address the non-blocking build warnings:

- Consolidate static/dynamic SweetAlert imports.
- Split large chunks.
- Remove unused imports in a dedicated cleanup pass.

### Priority 6 — Re-run Validation

After corrections, run:

```powershell
cd H:\apex\backend
python manage.py check
python manage.py makemigrations --check --dry-run
python -m pytest -q
```

```powershell
cd H:\apex\frontend
npx eslint src vite.config.js eslint.config.js --quiet
npm run build
```

## Final Assessment

No core framework or compilation errors were found at this stage. The verified problems are concentrated in data/configuration consistency and authorization:

- Missing or inactive feature catalog entries
- Missing default role permission mappings
- Migration drift from model/migration mismatch
- One academic bulk-publish authorization failure

These issues should be resolved before a full production deployment, because they affect module availability and role-based operation rather than merely causing compile-time failures.
