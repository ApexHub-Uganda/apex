from django.contrib import admin
from apps.attendance.models import (
    AttendanceRecord,
    SchoolGeofence,
    StaffSignInCalendarOverride,
    StaffSignInSchedule,
)


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ["date", "attendee_type", "student", "staff", "status"]


@admin.register(SchoolGeofence)
class SchoolGeofenceAdmin(admin.ModelAdmin):
    list_display = ["name", "tenant", "is_enabled", "buffer_meters", "updated_at"]
    list_filter = ["is_enabled"]


@admin.register(StaffSignInSchedule)
class StaffSignInScheduleAdmin(admin.ModelAdmin):
    list_display = ["tenant", "is_enabled", "opens_at", "closes_at", "updated_at"]
    list_filter = ["is_enabled"]


@admin.register(StaffSignInCalendarOverride)
class StaffSignInCalendarOverrideAdmin(admin.ModelAdmin):
    list_display = ["tenant", "name", "kind", "start_date", "end_date"]
    list_filter = ["kind"]
