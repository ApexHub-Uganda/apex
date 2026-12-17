# Feature Reference

Implemented features with code entry points. Use this when extending or debugging.

## Admissions

### Multi-school learner application portal

Public school discovery and applications, with school-owned intakes, campus-aware vacancies, versioned forms, applicant email-code accounts, private documents and controlled student enrollment.

| Area | Path |
|------|------|
| Detailed architecture, routes, models, security and extension guide | [ADMISSIONS_PORTAL.md](ADMISSIONS_PORTAL.md) |
| Domain models | `backend/apps/admissions/models.py` |
| Applicant auth + public/applicant APIs | `backend/apps/admissions/applicant_auth.py`, `portal_views.py` |
| Staff APIs + decisions/enrollment | `backend/apps/admissions/views.py`, `services.py` |
| API routes | `/api/v1/admissions/` in `backend/apps/admissions/urls.py` |
| Public UI | `frontend/src/pages/applicant/AdmissionPortal.jsx` (`/apply/*`) |
| School setup/review | `frontend/src/pages/school-admin/AdmissionConfiguration.jsx`, `AdmissionManagement.jsx` |
| Applicant API client | `frontend/src/services/applicantPortalService.js` |

The applicant token is intentionally distinct from the Apex Hub staff JWT. See the deep-dive document before modifying identity, tenant ownership, form versions, file access or admission-to-student behavior.

## Authentication

### Google sign-in and explicit account linking

Google Identity Services popup authorization-code sign-in integrated with the existing Apex Hub account, JWT, role and tenant behavior.

| Area | Path |
|------|------|
| Detailed flow, configuration, security and release checklist | [GOOGLE_SIGN_IN.md](GOOGLE_SIGN_IN.md) |
| Backend code exchange and account resolution | `backend/apps/accounts/google_auth.py` |
| Identity/state models | `backend/apps/accounts/models.py` (`GoogleIdentity`, `GoogleAuthNonce`) |
| API routes | `/api/v1/auth/google/*` in `backend/apps/accounts/urls.py` |
| GIS popup control | `frontend/src/components/auth/GoogleIdentityButton.jsx` |
| Existing login/context integration | `frontend/src/pages/auth/Login.jsx`, `frontend/src/context/AuthContext.jsx` |
| Account linking UI | Profile → Security in `frontend/src/pages/shared/ProfileWorkspace.jsx` |
| Tests | `backend/tests/test_google_auth.py`; password auth regression: `backend/tests/test_auth.py` |

Google identity establishes who signed in; Apex Hub remains authoritative for what that user may access and do.

### Password reset verification and completion

Password reset now uses a dedicated six-digit verification step followed by a short-lived, single-use reset grant and a separate new-password page. The legacy combined confirmation endpoint remains available for older clients.

| Area | Path |
|------|------|
| OTP/grant services and endpoints | `backend/apps/accounts/password_reset.py`, `views.py`, `urls.py` |
| Applicant-facing reset pages | `frontend/src/pages/auth/ResetPassword.jsx`, `NewPassword.jsx` |
| Frontend API methods | `frontend/src/services/authService.js` |

### Staff sign-in schedule and campus privacy

Optional tenant-local working days and check-in hours are enforced by the existing GPS/WebAuthn attendance service. School administrators can add closure and exceptional staff-workday ranges; disabled schedules preserve legacy attendance behavior. Live boundary maps and staff location details are administrator-only.

| Area | Path |
|------|------|
| Schedule/calendar models and migration | `backend/apps/attendance/models.py`, `migrations/0004_staff_signin_schedule_and_calendar.py` |
| Availability policy and administrator API | `backend/apps/attendance/staff_signin_schedule.py`, `staff_signin_views.py` |
| Existing attendance enforcement | `backend/apps/attendance/staff_geo_attendance.py` |
| Administrator settings and staff attendance UI | `frontend/src/pages/school-admin/StaffSignInSettings.jsx`, `StaffAttendance.jsx` |
| Detailed behavior and privacy rules | [STAFF_SIGN_IN.md](STAFF_SIGN_IN.md) |

## Platform — Super Admin

### Platform broadcasts (email / SMS / WhatsApp)

Database-driven multi-channel announcements to school admins.

| Area | Path |
|------|------|
| Models | `backend/apps/platform/models.py` → `PlatformBroadcast`, `PlatformBroadcastDelivery` |
| Service | `backend/apps/platform/services/broadcasts.py` |
| API | `PlatformBroadcastViewSet` in `views.py` |
| Providers | `backend/apps/platform/services/providers/` |
| UI | `frontend/src/pages/super-admin/Broadcast.jsx` |
| API client | `broadcastService` in `moduleService.js` |
| Tests | `backend/tests/test_platform_broadcast.py`, `test_integration_providers.py` |
| Docs | [BROADCAST_INTEGRATIONS.md](BROADCAST_INTEGRATIONS.md) |

**Actions:** preview, send, schedule, cancel, duplicate, delete, deliveries, channel_status.

**Statuses:** `draft` → `scheduled` → `sent` | `cancelled` | `expired`.

### Plan editor workspace

Full-page plan + feature assignment (replaces modal).

| Area | Path |
|------|------|
| Routes | `/super-admin/plans/new`, `/super-admin/plans/:planId/edit` |
| UI | `PlanEditor.jsx`, `components/PlanEditorWorkspace.jsx`, `hooks/usePlanEditor.js` |
| Inheritance | `backend/apps/subscriptions/plan_tiers.py` |
| Tests | `backend/tests/test_plan_inheritance.py` |

### Plan upgrade advertisements

Targeted upgrade promos in school notification feeds.

| Area | Path |
|------|------|
| Model | `PlanAdvertisement` |
| Service | `backend/apps/platform/services/plan_advertisements.py` |
| UI | `frontend/src/pages/super-admin/Advertise.jsx` |
| Tests | `backend/tests/test_plan_advertisements.py` |

### Maintenance mode

| Area | Path |
|------|------|
| Service | `backend/apps/platform/services/maintenance.py` |
| Middleware | `backend/apps/platform/middleware.py` |
| Frontend | `MaintenanceContext.jsx`, `MaintenanceBanner.jsx`, `pages/shared/Maintenance.jsx` |
| Tests | `backend/tests/test_maintenance_mode.py` |

Super admin bypasses blocking; banner shows for operators.

### Platform notifications (registration todos)

| Area | Path |
|------|------|
| Model | `PlatformNotification`, `PlatformNotificationReceipt` |
| UI | `frontend/src/pages/super-admin/NotificationsTodos.jsx` |
| Service | `backend/apps/platform/services/notification_feed.py` |

## Privacy documentation and notices

Public privacy pages are maintained separately from internal compliance and legal research. All website documents remain drafts pending organizational and qualified legal review. No user action on the site is represented as blanket consent.

| Area | Path |
|------|------|
| Public static policy site and manual GitHub Pages workflow | `privacy_policy/`, `.github/workflows/privacy-pages.yml` |
| Internal inventory, preliminary DPIA/data flow and risks | [PRIVACY_DATA_INVENTORY_AND_DPIA.md](PRIVACY_DATA_INVENTORY_AND_DPIA.md) |
| Organizational and technical remediation gaps | [PRIVACY_COMPLIANCE_GAP_REPORT.md](PRIVACY_COMPLIANCE_GAP_REPORT.md) |
| Regulatory research | [PRIVACY_REGULATORY_RESEARCH.md](PRIVACY_REGULATORY_RESEARCH.md) |
| Centralized policy links and contextual notices | `frontend/src/utils/privacyLinks.js`, `frontend/src/components/PrivacyNotice.jsx` |

See [privacy site publication and local preview instructions](../privacy_policy/README.md). The deployment workflow is manual-only; enabling Pages or publishing a legal notice requires explicit organizational approval.

## Subscriptions

### Plan feature inheritance

Higher tiers must include all lower-tier features.

| Area | Path |
|------|------|
| Logic | `backend/apps/subscriptions/plan_tiers.py` |
| Assignment | `assign_plan_features` in `services.py` |
| Upgrade catalog | `upgrade_services.py` |
| School UI copy | “Everything in Basic, plus…” in plan/upgrade pages |
| Tests | `test_plan_inheritance.py`, `test_plan_upgrade.py` |

### Subscription lifecycle (auto-expiry)

Calendar-based trial → grace → expired.

| Area | Path |
|------|------|
| Logic | `backend/apps/subscriptions/subscription_lifecycle.py` |
| Celery | `subscriptions/tasks.py` |
| Command | `management/commands/process_subscription_expiry.py` |
| Tests | `backend/tests/test_subscription_lifecycle.py` |

### Plan upgrade (school admin)

| Area | Path |
|------|------|
| UI | `frontend/src/pages/school-admin/PlanUpgrade.jsx` |
| API | `/subscriptions/upgrade/catalog/`, `/upgrade/checkout/` |
| Tests | `test_plan_upgrade.py` |

## Communication & notifications

### Notification delete (school + super admin)

Per-item and bulk delete with database-backed state.

| Area | Path |
|------|------|
| School API | `communication` notification ViewSet actions |
| Platform API | `PlatformNotificationViewSet` → `delete_notification`, `delete_all` |
| Feed API | `auth/notifications/feed/` delete actions |
| Tests | `backend/tests/test_notification_delete.py` |

### In-app notification feed

Synthetic items (plan ads) + real notifications; dismiss/delete per user.

| Area | Path |
|------|------|
| UI | `frontend/src/pages/shared/Notifications.jsx` |
| Service | `notificationFeedService` in `moduleService.js` |

## Integrations (stubs → deployment)

| Channel | Status | Doc |
|---------|--------|-----|
| Email (SMTP, SendGrid, Mailgun) | Payload ready; SMTP live when `INTEGRATION_LIVE_DISPATCH=true` | [INTEGRATIONS.md](INTEGRATIONS.md) |
| SMS (Twilio, AT, Nexmo) | Payload ready; HTTP stub | same |
| WhatsApp (Meta, Twilio, AT) | Payload ready; HTTP stub | [BROADCAST_INTEGRATIONS.md](BROADCAST_INTEGRATIONS.md) |
| Card / mobile money payments | Records failed txn; 402 response | [API.md](API.md) |

## Tenant administration

| Feature | Tests |
|---------|-------|
| Suspension / unsuspend | `test_tenant_suspension.py` |
| Isolation | `test_tenant_isolation.py` |
| School admin CRUD | `test_tenant_admin.py` |

## Extending a feature

1. Locate the row in this table.
2. Read the service module first (business rules).
3. Follow checklists in [DEVELOPMENT.md](DEVELOPMENT.md) and [BACKEND.md](BACKEND.md) / [FRONTEND.md](FRONTEND.md).
4. Add a row to this file when the feature is done.
