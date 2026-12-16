# Dashboard Metrics and Analytics Contract

## Scope

This document defines how Apex Hub dashboard values are produced, cached, presented, and tested. It covers platform dashboards, school dashboards, role workspaces, analytics pages, landing-page statistics, reports, and health metrics.

## Source-of-truth rules

1. Database state is the source of truth for operational records.
2. Live queries are used for current counts and totals.
3. Existing `DashboardSnapshot` records may be used only for cached or expensive historical metrics.
4. Every response is tenant-scoped unless the caller is a super administrator.
5. Soft-deleted records are excluded unless a report explicitly documents otherwise.
6. Currency amounts are aggregated without silently mixing currencies.
7. A missing metric is represented as `null` or `Unavailable`; it must not be presented as numeric zero.
8. A valid numeric zero is represented as `0`.

## Platform dashboard

Endpoint: `GET /api/v1/analytics/dashboard/platform/`

Primary sources:

- Tenants: school counts and growth
- Subscriptions: active, trial, grace-period, expired, and plan distribution
- Payment transactions: revenue and failed payment counts
- Students and staff: platform totals
- Login history and sessions: active usage
- Audit logs: recent platform activity
- `PlatformMetrics` and `SystemHealthLog`: health data

## School dashboard

Endpoint: `GET /api/v1/analytics/dashboard/school/`

Primary sources:

- Students
- Staff
- Classes
- Attendance records
- Fee payments and invoices
- Library, hostel, transport, inventory, HR, payroll, and communication models
- Tenant plan and role permissions

The response is filtered by the plan and by the signed-in user's feature/module permissions.

## Role workspaces

- Academic: `GET /api/v1/academics/workspace/`
- Finance: `GET /api/v1/finance/workspace/`
- HR: `GET /api/v1/hr/workspace/`
- Library: `GET /api/v1/library/workspace/`
- Hostel: `GET /api/v1/hostel/workspace/`

Workspace counts are live database counts. Fields omitted for an unavailable or unauthorized feature must not be rendered as a fabricated zero.

## Health metrics

`SystemHealthLog` stores sampled platform health state. `PlatformMetrics` stores the current persisted operational summary.

Uptime calculation:

1. Use healthy health-log ratio from the previous 30 days when logs exist.
2. Use `PlatformMetrics.uptime_percent` as the fallback.
3. Never use a fixed marketing uptime number.

Customer satisfaction, feature adoption, and support resolution are not valid metrics unless their source data is populated:

- Customer satisfaction requires survey data.
- Feature adoption requires usage or enabled-feature evidence.
- Support resolution requires support ticket history.

The API returns `null` for these values until real source data is available.

## Public marketing metrics

Endpoint: `GET /api/v1/subscriptions/marketing/`

The landing page receives live:

- Active school count
- Active student count
- Active teacher count
- Records managed
- Uptime
- Public plan and feature catalog

Static arrays may be used only for layout copy or explicitly labeled illustrative previews. They must not be described as live platform performance.

## Reporting

The generic reports page must never substitute mock report records after an API failure.

Module reports use database-backed report builders:

- Finance: `/api/v1/finance/reports/`
- HR: `/api/v1/hr/reports/`
- Library: `/api/v1/library/reports/`
- Hostel: `/api/v1/hostel/reports/`

## Missing versus zero

Frontend components must use this rule:

- `null`, `undefined`, or absent field: display `Unavailable` or `—`.
- `0`: display `0`.
- Loading: display a skeleton or loader.
- API error: display an error state and no fabricated rows.
- Empty valid collection: display an empty-state component.

## Future additions

Before adding customer satisfaction or NPS cards, implement one of:

- A database-backed survey-response model
- A verified customer-feedback integration
- A documentually auditable platform admin override with source metadata

Before adding support resolution data, implement support-ticket lifecycle records. Before adding live case-study KPIs, implement published case-study models with verification and effective dates.

## Validation

Run focused tests with:

```powershell
cd H:\apex\backend
python -m pytest tests/test_dashboard_context.py tests/test_marketing_catalog.py tests/test_role_feature_defaults.py
```

For full validation:

```powershell
python manage.py check
python -m pytest
```

Frontend validation:

```powershell
cd H:\apex\frontend
npm run build
```
