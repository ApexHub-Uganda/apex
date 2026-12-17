"""School-admin APIs for staff sign-in schedules and school-specific dates."""
from __future__ import annotations

from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.attendance.models import StaffSignInCalendarOverride, StaffSignInSchedule
from apps.attendance.staff_signin_schedule import schedule_payload, staff_signin_availability
from apps.core.constants import UserRole, normalize_role
from apps.core.permissions import TenantActivePermission
from apps.tenants.role_permissions import user_is_school_admin


def _authorized_tenant(request):
    user = request.user
    if not (
        user_is_school_admin(user)
        or normalize_role(getattr(user, "role", "")) == UserRole.SCHOOL_ADMIN
    ):
        return None, Response({"success": False, "message": "Only a school administrator can manage staff sign-in settings."}, status=403)
    tenant = getattr(user, "tenant", None)
    if tenant is None:
        return None, Response({"success": False, "message": "No school is associated with this account."}, status=400)
    return tenant, None


class StaffSignInScheduleInputSerializer(serializers.Serializer):
    is_enabled = serializers.BooleanField(required=False)
    working_days = serializers.ListField(
        child=serializers.IntegerField(min_value=0, max_value=6), required=False, allow_empty=True,
    )
    opens_at = serializers.TimeField(required=False, allow_null=True)
    closes_at = serializers.TimeField(required=False, allow_null=True)

    def validate(self, attrs):
        current = self.context.get("current")
        enabled = attrs.get("is_enabled", getattr(current, "is_enabled", False))
        days = attrs.get("working_days", getattr(current, "working_days", [])) or []
        opens_at = attrs.get("opens_at", getattr(current, "opens_at", None))
        closes_at = attrs.get("closes_at", getattr(current, "closes_at", None))

        if len(days) != len(set(days)):
            raise serializers.ValidationError({"working_days": "Each weekday can only be selected once."})
        if enabled and not days:
            raise serializers.ValidationError({"working_days": "Select at least one staff working day before enabling the schedule."})
        if enabled and (opens_at is None or closes_at is None):
            raise serializers.ValidationError({"opens_at": "Set both opening and closing times before enabling the schedule."})
        if enabled and opens_at is not None and closes_at is not None and closes_at <= opens_at:
            raise serializers.ValidationError({"closes_at": "Closing time must be later than opening time. Overnight windows are not supported."})
        return attrs


class StaffSignInCalendarOverrideSerializer(serializers.ModelSerializer):
    class Meta:
        model = StaffSignInCalendarOverride
        fields = ["id", "name", "kind", "start_date", "end_date", "notes", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate(self, attrs):
        start_date = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end_date = attrs.get("end_date", getattr(self.instance, "end_date", None))
        if start_date and end_date and end_date < start_date:
            raise serializers.ValidationError({"end_date": "End date must be on or after the start date."})
        return attrs


class StaffSignInScheduleView(APIView):
    permission_classes = [IsAuthenticated, TenantActivePermission]

    def get(self, request):
        tenant, error = _authorized_tenant(request)
        if error:
            return error
        overrides = StaffSignInCalendarOverride.all_objects.filter(
            tenant=tenant, is_deleted=False,
        ).order_by("start_date", "name")
        return Response({"success": True, "data": {
            "schedule": schedule_payload(tenant),
            "availability": staff_signin_availability(tenant=tenant),
            "overrides": StaffSignInCalendarOverrideSerializer(overrides, many=True).data,
        }})

    def put(self, request):
        return self._save(request)

    def patch(self, request):
        return self._save(request)

    def _save(self, request):
        tenant, error = _authorized_tenant(request)
        if error:
            return error
        schedule = StaffSignInSchedule.all_objects.filter(tenant=tenant, is_deleted=False).first()
        create_new = schedule is None
        serializer = StaffSignInScheduleInputSerializer(
            data=request.data,
            partial=request.method == "PATCH",
            context={"current": schedule},
        )
        serializer.is_valid(raise_exception=True)
        if create_new:
            schedule = StaffSignInSchedule(tenant=tenant)
        for field, value in serializer.validated_data.items():
            setattr(schedule, field, value)
        schedule.updated_by = request.user
        if create_new:
            schedule.created_by = request.user
        schedule.save()
        return Response({
            "success": True,
            "message": "Staff sign-in schedule saved.",
            "data": {"schedule": schedule_payload(tenant), "availability": staff_signin_availability(tenant=tenant)},
        })


class StaffSignInCalendarOverrideListCreateView(APIView):
    permission_classes = [IsAuthenticated, TenantActivePermission]

    def get(self, request):
        tenant, error = _authorized_tenant(request)
        if error:
            return error
        overrides = StaffSignInCalendarOverride.all_objects.filter(
            tenant=tenant, is_deleted=False,
        ).order_by("start_date", "name")
        return Response({"success": True, "data": StaffSignInCalendarOverrideSerializer(overrides, many=True).data})

    def post(self, request):
        tenant, error = _authorized_tenant(request)
        if error:
            return error
        serializer = StaffSignInCalendarOverrideSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        override = serializer.save(tenant=tenant, created_by=request.user, updated_by=request.user)
        return Response({
            "success": True,
            "message": "Staff calendar exception saved.",
            "data": StaffSignInCalendarOverrideSerializer(override).data,
        }, status=status.HTTP_201_CREATED)


class StaffSignInCalendarOverrideDetailView(APIView):
    permission_classes = [IsAuthenticated, TenantActivePermission]

    def delete(self, request, override_id):
        tenant, error = _authorized_tenant(request)
        if error:
            return error
        override = StaffSignInCalendarOverride.all_objects.filter(
            tenant=tenant, pk=override_id, is_deleted=False,
        ).first()
        if not override:
            return Response({"success": False, "message": "Calendar exception not found."}, status=404)
        override.soft_delete(request.user)
        return Response({"success": True, "message": "Staff calendar exception removed."})
