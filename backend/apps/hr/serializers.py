from rest_framework import serializers

from apps.hr.models import (
    EmploymentHistory, Leave, LeaveBalance, LeaveType, PerformanceReview, Position,
    StaffContract, StaffDiscipline, StaffDocument, StaffQualification, WorkSchedule,
)
from apps.tenants.role_permissions import user_can_access_feature


class TenantValidatedSerializer(serializers.ModelSerializer):
    def _check_tenant(self, value, label):
        request = self.context.get("request")
        tenant_id = getattr(getattr(request, "user", None), "tenant_id", None)
        if value is not None and tenant_id and getattr(value, "tenant_id", None) != tenant_id:
            raise serializers.ValidationError(f"{label} must belong to your school.")
        return value


class LeaveTypeSerializer(TenantValidatedSerializer):
    class Meta:
        model = LeaveType
        fields = "__all__"
        read_only_fields = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted"]

    def validate_max_days_per_year(self, value):
        if value < 0:
            raise serializers.ValidationError("Cannot be negative.")
        return value


class PositionSerializer(TenantValidatedSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True, default="")

    class Meta:
        model = Position
        fields = "__all__"
        read_only_fields = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted"]

    def validate_department(self, value):
        return self._check_tenant(value, "Department")


class LeaveSerializer(TenantValidatedSerializer):
    staff_name = serializers.CharField(source="staff.full_name", read_only=True)
    leave_type_name = serializers.CharField(source="leave_type_ref.name", read_only=True, default="")

    class Meta:
        model = Leave
        fields = "__all__"
        read_only_fields = [
            "id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted",
            "status", "approved_by", "approval_date", "rejection_reason", "days",
        ]

    def validate_staff(self, value):
        return self._check_tenant(value, "Employee")

    def validate_leave_type_ref(self, value):
        return self._check_tenant(value, "Leave type")

    def validate(self, attrs):
        data = super().validate(attrs)
        start = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end = attrs.get("end_date", getattr(self.instance, "end_date", None))
        staff = attrs.get("staff", getattr(self.instance, "staff", None))
        if self.instance and (self.instance.status != "pending" or "status" in attrs):
            raise serializers.ValidationError("Only pending leave requests can be edited; use a workflow action to withdraw them.")
        if start and end:
            if end < start:
                raise serializers.ValidationError({"end_date": "End date must be on or after start date."})
            if start.year != end.year:
                raise serializers.ValidationError({"end_date": "A leave request must be within one calendar year."})
            if staff:
                conflicts = Leave.objects.filter(
                    tenant=staff.tenant,
                    staff=staff,
                    is_deleted=False,
                    status__in=["pending", "approved"],
                    start_date__lte=end,
                    end_date__gte=start,
                )
                if self.instance:
                    conflicts = conflicts.exclude(pk=self.instance.pk)
                if conflicts.exists():
                    raise serializers.ValidationError("This request overlaps another pending or approved leave.")
            attrs["days"] = (end - start).days + 1
        return data


class PerformanceReviewSerializer(TenantValidatedSerializer):
    staff_name = serializers.CharField(source="staff.full_name", read_only=True)

    class Meta:
        model = PerformanceReview
        fields = "__all__"
        read_only_fields = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted", "reviewer", "status", "submitted_at"]

    def validate_staff(self, value):
        return self._check_tenant(value, "Employee")

    def validate(self, attrs):
        data = super().validate(attrs)
        start = attrs.get("review_period_start", getattr(self.instance, "review_period_start", None))
        end = attrs.get("review_period_end", getattr(self.instance, "review_period_end", None))
        if start and end and end < start:
            raise serializers.ValidationError({"review_period_end": "End date must be on or after the start date."})
        if self.instance and self.instance.status != "draft":
            raise serializers.ValidationError("Submitted reviews are immutable.")
        return data


class StaffContractSerializer(TenantValidatedSerializer):
    staff_name = serializers.CharField(source="staff.full_name", read_only=True)
    position_title = serializers.CharField(source="position.title", read_only=True, default="")

    class Meta:
        model = StaffContract
        fields = "__all__"
        read_only_fields = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted"]

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        user = getattr(request, "user", None)
        tenant = getattr(user, "tenant", None)
        if not user_can_access_feature(tenant, user, "salary_structures", require_write=True):
            fields.pop("salary_amount", None)
        return fields

    def validate_staff(self, value):
        return self._check_tenant(value, "Employee")

    def validate_position(self, value):
        return self._check_tenant(value, "Position")

    def validate(self, attrs):
        data = super().validate(attrs)
        start = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end = attrs.get("end_date", getattr(self.instance, "end_date", None))
        if start and end and end < start:
            raise serializers.ValidationError({"end_date": "End date must be on or after start date."})
        return data


class StaffDisciplineSerializer(TenantValidatedSerializer):
    staff_name = serializers.CharField(source="staff.full_name", read_only=True)

    class Meta:
        model = StaffDiscipline
        fields = "__all__"
        read_only_fields = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted", "recorded_by"]

    def validate_staff(self, value):
        return self._check_tenant(value, "Employee")


class StaffDocumentSerializer(TenantValidatedSerializer):
    staff_name = serializers.CharField(source="staff.full_name", read_only=True)
    has_file = serializers.SerializerMethodField()

    class Meta:
        model = StaffDocument
        exclude = ["file"]
        read_only_fields = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted"]

    def get_has_file(self, obj):
        return bool(obj.file)

    def validate_staff(self, value):
        return self._check_tenant(value, "Employee")


class StaffQualificationSerializer(TenantValidatedSerializer):
    staff_name = serializers.CharField(source="staff.full_name", read_only=True)

    class Meta:
        model = StaffQualification
        fields = "__all__"
        read_only_fields = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted"]

    def validate_staff(self, value):
        return self._check_tenant(value, "Employee")


class WorkScheduleSerializer(TenantValidatedSerializer):
    staff_name = serializers.CharField(source="staff.full_name", read_only=True)

    class Meta:
        model = WorkSchedule
        fields = "__all__"
        read_only_fields = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted"]

    def validate_staff(self, value):
        return self._check_tenant(value, "Employee")

    def validate(self, attrs):
        data = super().validate(attrs)
        start = attrs.get("start_time", getattr(self.instance, "start_time", None))
        end = attrs.get("end_time", getattr(self.instance, "end_time", None))
        if start and end and end <= start:
            raise serializers.ValidationError({"end_time": "End time must be later than start time."})
        return data


class LeaveBalanceSerializer(TenantValidatedSerializer):
    leave_type_name = serializers.CharField(source="leave_type.name", read_only=True)
    staff_name = serializers.CharField(source="staff.full_name", read_only=True)

    class Meta:
        model = LeaveBalance
        fields = "__all__"
        read_only_fields = ["id", "tenant", "staff", "leave_type", "year", "allocated_days", "used_days", "adjusted_days", "created_at", "updated_at", "created_by", "updated_by", "is_deleted"]

    def validate_staff(self, value):
        return self._check_tenant(value, "Employee")

    def validate_leave_type(self, value):
        return self._check_tenant(value, "Leave type")


class EmploymentHistorySerializer(TenantValidatedSerializer):
    staff_name = serializers.CharField(source="staff.full_name", read_only=True)

    class Meta:
        model = EmploymentHistory
        fields = "__all__"
        read_only_fields = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted"]

    def validate_staff(self, value):
        return self._check_tenant(value, "Employee")
