from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import pytest
from rest_framework.test import APIClient

from apps.academics.models import AcademicYear, Term
from apps.attendance.models import StaffSignInCalendarOverride, StaffSignInSchedule
from apps.attendance.staff_signin_schedule import staff_signin_availability


@pytest.mark.django_db
class TestStaffSignInSchedule:
    def test_disabled_schedule_preserves_legacy_availability(self, tenant):
        result = staff_signin_availability(tenant=tenant, now=datetime(2026, 12, 14, 10, tzinfo=ZoneInfo("Africa/Kampala")))
        assert result["available"] is True
        assert result["enforced"] is False

    def test_active_schedule_uses_tenant_local_day_hours_and_term(self, tenant):
        tenant.timezone = "Africa/Kampala"
        tenant.save(update_fields=["timezone"])
        year = AcademicYear.objects.create(
            tenant=tenant, name="2026", start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
        )
        Term.objects.create(
            tenant=tenant, academic_year=year, name="Term 3", start_date=date(2026, 12, 1),
            end_date=date(2026, 12, 20),
        )
        StaffSignInSchedule.objects.create(
            tenant=tenant, is_enabled=True, working_days=[0, 1, 2, 3, 4],
            opens_at=time(7), closes_at=time(9),
        )
        local_now = datetime(2026, 12, 14, 8, tzinfo=ZoneInfo("Africa/Kampala"))  # Monday
        assert staff_signin_availability(tenant=tenant, now=local_now)["available"] is True
        assert staff_signin_availability(tenant=tenant, now=local_now.replace(hour=10))["code"] == "window_closed"
        assert staff_signin_availability(tenant=tenant, now=local_now.replace(day=13))["code"] == "non_working_day"

    def test_closure_takes_precedence_and_workday_can_override_term_gap(self, tenant):
        StaffSignInSchedule.objects.create(
            tenant=tenant, is_enabled=True, working_days=[0], opens_at=time(7), closes_at=time(9),
        )
        local_now = datetime(2026, 12, 14, 8, tzinfo=ZoneInfo("Africa/Kampala"))
        StaffSignInCalendarOverride.objects.create(
            tenant=tenant, name="School holiday", kind=StaffSignInCalendarOverride.CLOSURE,
            start_date=date(2026, 12, 14), end_date=date(2026, 12, 14),
        )
        assert staff_signin_availability(tenant=tenant, now=local_now)["code"] == "school_closure"

        StaffSignInCalendarOverride.objects.filter(tenant=tenant).delete()
        StaffSignInCalendarOverride.objects.create(
            tenant=tenant, name="Staff planning", kind=StaffSignInCalendarOverride.STAFF_WORKDAY,
            start_date=date(2026, 12, 14), end_date=date(2026, 12, 14),
        )
        result = staff_signin_availability(tenant=tenant, now=local_now)
        assert result["available"] is True
        assert result["staff_workday_exception"] is True

    def test_schedule_configuration_is_admin_only_and_tenant_scoped(self, tenant, school_admin, teacher_user):
        client = APIClient()
        client.force_authenticate(user=teacher_user)
        forbidden = client.put("/api/v1/attendance/staff/sign-in-schedule/", {
            "is_enabled": True, "working_days": [0], "opens_at": "07:00", "closes_at": "09:00",
        }, format="json")
        assert forbidden.status_code == 403

        client.force_authenticate(user=school_admin)
        saved = client.put("/api/v1/attendance/staff/sign-in-schedule/", {
            "is_enabled": True, "working_days": [0, 1, 2, 3, 4], "opens_at": "07:00", "closes_at": "09:00",
        }, format="json")
        assert saved.status_code == 200
        assert StaffSignInSchedule.objects.filter(tenant=tenant, is_enabled=True).exists()
