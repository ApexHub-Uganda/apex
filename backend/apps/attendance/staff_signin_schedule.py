"""Tenant-local staff check-in schedule and calendar availability rules."""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.conf import settings
from django.utils import timezone

from apps.academics.models import Term
from apps.attendance.models import StaffSignInCalendarOverride, StaffSignInSchedule


def tenant_timezone(tenant) -> ZoneInfo:
    name = (getattr(tenant, "timezone", "") or settings.TIME_ZONE or "UTC").strip()
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo(settings.TIME_ZONE or "UTC")


def _unavailable(code: str, reason: str, *, schedule=None, local_now=None) -> dict:
    return {
        "available": False,
        "enforced": True,
        "code": code,
        "reason": reason,
        "date": local_now.date().isoformat() if local_now else None,
        "time": local_now.strftime("%H:%M") if local_now else None,
        "timezone": getattr(local_now.tzinfo, "key", None) if local_now else None,
        "opens_at": schedule.opens_at.strftime("%H:%M") if schedule and schedule.opens_at else None,
        "closes_at": schedule.closes_at.strftime("%H:%M") if schedule and schedule.closes_at else None,
    }


def staff_signin_availability(*, tenant, now=None) -> dict:
    """Return the backend-authoritative check-in window for one tenant and instant."""
    if tenant is None or getattr(tenant, "is_suspended", False):
        return _unavailable("school_inactive", "Staff sign-in is unavailable for this school.")

    schedule = StaffSignInSchedule.all_objects.filter(
        tenant=tenant,
        is_deleted=False,
    ).first()
    if not schedule or not schedule.is_enabled:
        # A disabled schedule intentionally preserves existing check-in behavior.
        return {
            "available": True,
            "enforced": False,
            "code": "schedule_not_enforced",
            "reason": "No staff sign-in schedule is enforced. Existing school attendance rules remain active.",
            "timezone": getattr(tenant, "timezone", None) or settings.TIME_ZONE,
        }

    zone = tenant_timezone(tenant)
    instant = now or timezone.now()
    local_now = timezone.localtime(instant, zone)
    local_date = local_now.date()

    if not schedule.working_days or schedule.opens_at is None or schedule.closes_at is None:
        return _unavailable("schedule_incomplete", "Staff sign-in schedule is enabled but has incomplete days or hours. Contact your school administrator.", schedule=schedule, local_now=local_now)

    overrides = StaffSignInCalendarOverride.all_objects.filter(
        tenant=tenant,
        is_deleted=False,
        start_date__lte=local_date,
        end_date__gte=local_date,
    )
    if overrides.filter(kind=StaffSignInCalendarOverride.CLOSURE).exists():
        closure = overrides.filter(kind=StaffSignInCalendarOverride.CLOSURE).order_by("-created_at").first()
        return _unavailable("school_closure", f"Staff sign-in is unavailable during the scheduled closure: {closure.name}.", schedule=schedule, local_now=local_now)

    staff_workday = overrides.filter(kind=StaffSignInCalendarOverride.STAFF_WORKDAY).exists()
    if not staff_workday:
        active_term_dates = Term.objects.filter(
            tenant=tenant,
            is_deleted=False,
            academic_year__tenant=tenant,
            academic_year__is_deleted=False,
            start_date__lte=local_date,
            end_date__gte=local_date,
            academic_year__start_date__lte=local_date,
            academic_year__end_date__gte=local_date,
        ).values_list("mid_term_break_start", "mid_term_break_end")
        has_active_term = any(
            not (break_start and break_end and break_start <= local_date <= break_end)
            for break_start, break_end in active_term_dates
        )
        if not has_active_term:
            return _unavailable("outside_academic_term", "The current date is outside an active academic term. Contact your school administrator if staff are expected to work today.", schedule=schedule, local_now=local_now)

        if local_date.weekday() not in schedule.working_days:
            return _unavailable("non_working_day", "Today is not one of the school's configured staff working days.", schedule=schedule, local_now=local_now)

    local_time = local_now.timetz().replace(tzinfo=None)
    if local_time < schedule.opens_at:
        return _unavailable("not_open", f"Staff sign-in opens at {schedule.opens_at.strftime('%H:%M')} ({zone.key}).", schedule=schedule, local_now=local_now)
    if local_time >= schedule.closes_at:
        return _unavailable("window_closed", f"The staff sign-in window closed at {schedule.closes_at.strftime('%H:%M')} ({zone.key}).", schedule=schedule, local_now=local_now)

    return {
        "available": True,
        "enforced": True,
        "code": "available",
        "reason": "Staff sign-in is available now.",
        "date": local_date.isoformat(),
        "time": local_now.strftime("%H:%M"),
        "timezone": zone.key,
        "opens_at": schedule.opens_at.strftime("%H:%M"),
        "closes_at": schedule.closes_at.strftime("%H:%M"),
        "staff_workday_exception": staff_workday,
    }


def schedule_payload(tenant) -> dict:
    schedule = StaffSignInSchedule.all_objects.filter(tenant=tenant, is_deleted=False).first()
    if not schedule:
        return {
            "is_enabled": False,
            "working_days": [],
            "opens_at": None,
            "closes_at": None,
            "timezone": tenant_timezone(tenant).key,
        }
    return {
        "id": str(schedule.id),
        "is_enabled": schedule.is_enabled,
        "working_days": schedule.working_days or [],
        "opens_at": schedule.opens_at.strftime("%H:%M") if schedule.opens_at else None,
        "closes_at": schedule.closes_at.strftime("%H:%M") if schedule.closes_at else None,
        "timezone": tenant_timezone(tenant).key,
        "updated_at": schedule.updated_at.isoformat() if schedule.updated_at else None,
    }
