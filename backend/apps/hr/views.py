from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsStaffMember, RequiresFeature, TenantActivePermission
from apps.core.views import BaseModelViewSet
from apps.hr.models import (
    EmploymentHistory, Leave, LeaveBalance, LeaveType, PerformanceReview, Position,
    StaffContract, StaffDiscipline, StaffDocument, StaffQualification, WorkSchedule,
)
from apps.hr.reports import build_hr_analytics
from apps.hr.serializers import (
    EmploymentHistorySerializer, LeaveBalanceSerializer, LeaveSerializer, LeaveTypeSerializer,
    PerformanceReviewSerializer, PositionSerializer, StaffContractSerializer,
    StaffDisciplineSerializer, StaffDocumentSerializer, StaffQualificationSerializer,
    WorkScheduleSerializer,
)
from apps.hr.workflow import (
    HRWorkflowError, approve_leave, bulk_leave_action, create_leave_request,
    reject_leave, submit_performance_review, withdraw_leave,
)
from apps.hr.workspaces import build_hr_workspace


def _workflow_error(exc):
    code = status.HTTP_403_FORBIDDEN if exc.code.startswith("forbidden") else status.HTTP_400_BAD_REQUEST
    return Response({"success": False, "error": {"code": exc.code, "detail": exc.message}}, status=code)


class FeatureGatedHRViewSet(BaseModelViewSet):
    permission_classes = [IsStaffMember, TenantActivePermission]


class LeaveViewSet(FeatureGatedHRViewSet):
    required_feature_key = "leave_requests"
    queryset = Leave.objects.select_related("staff", "approved_by", "leave_type_ref")
    serializer_class = LeaveSerializer
    filterset_fields = ["staff", "status", "leave_type", "leave_type_ref"]
    search_fields = ["staff__first_name", "staff__last_name", "reason"]
    ordering_fields = ["start_date", "end_date", "created_at", "status"]

    def perform_create(self, serializer):
        data = serializer.validated_data
        staff = data["staff"]
        if staff.tenant_id != self.request.user.tenant_id:
            raise ValidationError({"staff": "Employee must belong to your school."})
        leave_type_ref = data.get("leave_type_ref")
        leave_type = (leave_type_ref.code or leave_type_ref.name) if leave_type_ref else data.get("leave_type", "")
        try:
            serializer.instance = create_leave_request(
                tenant=self.request.user.tenant,
                staff=staff,
                user=self.request.user,
                leave_type=leave_type,
                start_date=data["start_date"],
                end_date=data["end_date"],
                reason=data.get("reason", ""),
            )
        except HRWorkflowError as exc:
            raise ValidationError({"code": exc.code, "detail": exc.message}) from exc

    def update(self, request, *args, **kwargs):
        from rest_framework.exceptions import MethodNotAllowed
        raise MethodNotAllowed("PUT", detail="Submitted leave changes use the withdraw action and a new request.")

    partial_update = update

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        leave = self.get_object()
        try:
            leave = approve_leave(leave=leave, user=request.user)
        except HRWorkflowError as exc:
            return _workflow_error(exc)
        return Response({"success": True, "data": self.get_serializer(leave).data})

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        leave = self.get_object()
        try:
            leave = reject_leave(leave=leave, user=request.user, reason=request.data.get("reason", ""))
        except HRWorkflowError as exc:
            return _workflow_error(exc)
        return Response({"success": True, "data": self.get_serializer(leave).data})

    @action(detail=True, methods=["post"])
    def withdraw(self, request, pk=None):
        leave = self.get_object()
        try:
            leave = withdraw_leave(leave=leave, user=request.user)
        except HRWorkflowError as exc:
            return _workflow_error(exc)
        return Response({"success": True, "data": self.get_serializer(leave).data})


class PerformanceReviewViewSet(FeatureGatedHRViewSet):
    required_feature_key = "performance_reviews"
    queryset = PerformanceReview.objects.select_related("staff", "reviewer")
    serializer_class = PerformanceReviewSerializer
    filterset_fields = ["staff", "status"]
    search_fields = ["staff__first_name", "staff__last_name", "goals"]

    def perform_create(self, serializer):
        staff = serializer.validated_data["staff"]
        if staff.tenant_id != self.request.user.tenant_id:
            raise ValidationError({"staff": "Employee must belong to your school."})
        serializer.save(reviewer=self.request.user)

    def update(self, request, *args, **kwargs):
        from rest_framework.exceptions import MethodNotAllowed
        raise MethodNotAllowed("PUT", detail="Review state changes use the submit and acknowledge actions.")

    partial_update = update

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        review = self.get_object()
        try:
            review = submit_performance_review(review=review, user=request.user)
        except HRWorkflowError as exc:
            return _workflow_error(exc)
        return Response({"success": True, "data": self.get_serializer(review).data})

    @action(detail=True, methods=["post"])
    def acknowledge(self, request, pk=None):
        review = self.get_object()
        if review.status != "submitted":
            return Response({"success": False, "detail": "Only submitted reviews can be acknowledged."}, status=400)
        if not review.staff.user_id or review.staff.user_id != request.user.id:
            from apps.hr.scoping import user_can_manage_performance_reviews
            if not user_can_manage_performance_reviews(request.user, review.tenant):
                return Response({"success": False, "detail": "Only the employee or an authorized HR user can acknowledge this review."}, status=403)
        review.status = "acknowledged"
        review.updated_by = request.user
        review.save(update_fields=["status", "updated_by", "updated_at"])
        return Response({"success": True, "data": self.get_serializer(review).data})


class LeaveTypeViewSet(FeatureGatedHRViewSet):
    required_feature_key = "leave_types"
    queryset = LeaveType.objects.all()
    serializer_class = LeaveTypeSerializer
    search_fields = ["name", "code"]


class PositionViewSet(FeatureGatedHRViewSet):
    required_feature_key = "positions"
    queryset = Position.objects.select_related("department")
    serializer_class = PositionSerializer
    search_fields = ["title", "code", "department__name"]
    filterset_fields = ["department", "is_active"]


class StaffContractViewSet(FeatureGatedHRViewSet):
    required_feature_key = "staff_contracts"
    queryset = StaffContract.objects.select_related("staff", "position")
    serializer_class = StaffContractSerializer
    filterset_fields = ["staff", "status", "contract_type", "position"]
    ordering_fields = ["start_date", "end_date", "created_at"]

    def perform_create(self, serializer):
        staff = serializer.validated_data["staff"]
        if staff.tenant_id != self.request.user.tenant_id:
            raise ValidationError({"staff": "Employee must belong to your school."})
        serializer.save()


class StaffDisciplineViewSet(FeatureGatedHRViewSet):
    required_feature_key = "staff_discipline"
    queryset = StaffDiscipline.objects.select_related("staff", "recorded_by")
    serializer_class = StaffDisciplineSerializer
    filterset_fields = ["staff", "severity", "status", "category"]

    def perform_create(self, serializer):
        staff = serializer.validated_data["staff"]
        if staff.tenant_id != self.request.user.tenant_id:
            raise ValidationError({"staff": "Employee must belong to your school."})
        serializer.save(recorded_by=self.request.user)


class StaffDocumentViewSet(FeatureGatedHRViewSet):
    required_feature_key = "staff_documents"
    queryset = StaffDocument.objects.select_related("staff")
    serializer_class = StaffDocumentSerializer
    filterset_fields = ["staff", "document_type", "expiry_date"]

    def perform_create(self, serializer):
        staff = serializer.validated_data["staff"]
        if staff.tenant_id != self.request.user.tenant_id:
            raise ValidationError({"staff": "Employee must belong to your school."})
        serializer.save()


class StaffQualificationViewSet(FeatureGatedHRViewSet):
    required_feature_key = "staff_qualifications"
    queryset = StaffQualification.objects.select_related("staff")
    serializer_class = StaffQualificationSerializer
    filterset_fields = ["staff", "qualification_type", "year_obtained"]

    def perform_create(self, serializer):
        staff = serializer.validated_data["staff"]
        if staff.tenant_id != self.request.user.tenant_id:
            raise ValidationError({"staff": "Employee must belong to your school."})
        serializer.save()


class WorkScheduleViewSet(FeatureGatedHRViewSet):
    required_feature_key = "work_schedules"
    queryset = WorkSchedule.objects.select_related("staff")
    serializer_class = WorkScheduleSerializer
    filterset_fields = ["staff", "day_of_week", "is_active"]

    def perform_create(self, serializer):
        staff = serializer.validated_data["staff"]
        if staff.tenant_id != self.request.user.tenant_id:
            raise ValidationError({"staff": "Employee must belong to your school."})
        serializer.save()


class LeaveBalanceViewSet(FeatureGatedHRViewSet):
    required_feature_key = "leave_requests"
    queryset = LeaveBalance.objects.select_related("staff", "leave_type")
    serializer_class = LeaveBalanceSerializer
    http_method_names = ["get", "head", "options"]
    filterset_fields = ["staff", "leave_type", "year"]


class EmploymentHistoryViewSet(FeatureGatedHRViewSet):
    required_feature_key = "staff_management"
    queryset = EmploymentHistory.objects.select_related("staff", "recorded_by")
    serializer_class = EmploymentHistorySerializer
    http_method_names = ["get", "head", "options"]
    filterset_fields = ["staff", "change_type"]


class HRAnalyticsView(APIView):
    permission_classes = [IsAuthenticated, IsStaffMember, TenantActivePermission, RequiresFeature("hr_analytics")]

    def get(self, request):
        if request.user.tenant is None:
            return Response({"success": True, "data": {"summary": {}, "leave_by_type": [], "staff_by_status": []}})
        return Response({"success": True, "data": build_hr_analytics(tenant=request.user.tenant)})


class HRWorkspaceView(APIView):
    permission_classes = [IsAuthenticated, IsStaffMember, TenantActivePermission, RequiresFeature("hr_manager_workspace")]

    def get(self, request):
        if request.user.tenant is None:
            return Response({"success": True, "data": {"counts": {}, "queues": {}, "quick_links": []}})
        return Response({"success": True, "data": build_hr_workspace(tenant=request.user.tenant, user=request.user)})


class LeaveApprovalQueueView(APIView):
    permission_classes = [IsAuthenticated, IsStaffMember, TenantActivePermission, RequiresFeature("leave_requests")]

    def get(self, request):
        qs = Leave.objects.filter(tenant=request.user.tenant, is_deleted=False, status="pending").select_related("staff", "leave_type_ref").order_by("start_date")
        return Response({"success": True, "data": {"count": qs.count(), "leaves": LeaveSerializer(qs[:100], many=True, context={"request": request}).data}})


class LeaveBulkWorkflowView(APIView):
    permission_classes = [IsAuthenticated, IsStaffMember, TenantActivePermission, RequiresFeature("leave_requests")]

    def post(self, request):
        ids = request.data.get("leave_ids", [])
        if not isinstance(ids, list) or not ids or len(ids) > 100:
            return Response({"detail": "Provide between 1 and 100 leave request IDs."}, status=400)
        try:
            result = bulk_leave_action(tenant=request.user.tenant, user=request.user, action=request.data.get("action", ""), leave_ids=ids)
        except HRWorkflowError as exc:
            return _workflow_error(exc)
        return Response({"success": True, "data": result})
