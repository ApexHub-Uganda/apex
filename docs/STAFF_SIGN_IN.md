# Staff Sign-In Schedule and Privacy

## Purpose

Staff check-in can optionally be restricted by each school's configured working days, local opening and closing time, academic term dates, and school calendar exceptions. The feature extends the existing staff GPS and WebAuthn attendance flow; it does not create a separate attendance record or alter role-based attendance sharing.

## Existing attendance integration

The attendance endpoints remain under `/api/v1/attendance/`. `staff/status/` returns the current check-in state and the server-computed `availability`. `staff/check-in/` independently recomputes availability before writing an `AttendanceRecord`, so the UI state is informative and the server remains authoritative. `staff/check-out/` continues to use the existing attendance record. Tenant-local dates and times use the school's configured `Tenant.timezone`.

The existing geofence and WebAuthn checks still apply. Staff sign-in schedule configuration does not disable or weaken either control. The schedule is disabled by default, preserving prior behavior until a school administrator enables it.

## School administrator configuration

School administrators can configure the schedule from **School Admin → Settings → Staff sign-in times** or through:

- `GET /api/v1/attendance/staff/sign-in-schedule/`: read schedule, current availability, and calendar exceptions.
- `PUT` / `PATCH /api/v1/attendance/staff/sign-in-schedule/`: save enabled state, ISO weekdays (Monday `0` through Sunday `6`), and local opening/closing times.
- `GET` / `POST /api/v1/attendance/staff/sign-in-calendar/`: list or create a date-range exception.
- `DELETE /api/v1/attendance/staff/sign-in-calendar/{id}/`: soft-delete an exception.

All configuration calls require an authenticated school administrator and are scoped to that administrator's tenant. Schedule windows cannot span midnight. Enabling requires at least one workday and both times.

## Availability rules

The server evaluates rules in this order:

1. An inactive or suspended tenant is unavailable.
2. If the schedule is disabled or absent, legacy attendance availability is preserved.
3. A matching school-closure exception blocks sign-in.
4. A matching staff-workday exception allows the date despite a missing term or a normally excluded weekday; configured opening and closing hours still apply.
5. Otherwise the date must fall within an academic year and term, outside configured mid-term break dates, and on a configured staff working day.
6. The tenant-local time must be at or after opening and strictly before closing.

A closure takes precedence over a staff-workday exception. Academic year and term dates use inclusive boundaries; mid-term break dates are excluded inclusively when both break dates are configured. Invalid tenant timezones fall back to the application timezone.

## Data model

- `StaffSignInSchedule`: one optional schedule per tenant; disabled by default.
- `StaffSignInCalendarOverride`: tenant-owned `closure` or `staff_workday` date range with a label and optional notes.

The migration is additive. Existing tenants receive no schedule rows and retain current check-in behavior. Calendar exceptions are soft-deleted through the project's `BaseModel` lifecycle convention.

## Privacy controls

The live campus map and live location preview are administrator-only in the staff attendance page. Geofence vertices and staff check-in coordinates are not included in ordinary staff status/location-check responses. The geofence read endpoint is restricted to administrators; location evaluation returns only a non-sensitive geofence summary. Check-in enforcement still uses the stored polygon on the server.

## Frontend behavior

The existing staff attendance UI shows the backend's availability reason and disables check-in when a schedule blocks it. It still submits through the existing attendance service and authentication context. Configuration is exposed as a settings page; no new account, role, or attendance workflow is introduced.

## Verification and operations

Apply the normal Django migration process for the attendance app. Review the school's timezone before enabling the schedule. Tests should cover disabled legacy behavior, term and weekday checks, opening/closing boundaries, closure precedence, staff-workday exceptions, administrator-only configuration, and existing GPS/geofence/WebAuthn attendance behavior.
