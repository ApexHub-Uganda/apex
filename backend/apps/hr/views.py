from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsStaffMember, TenantActivePermission
from apps.core.views import BaseModelViewSet
from apps.hr.models import Leave, PerformanceReview
from apps.hr.reports import build_hr_analytics
from apps.hr.serializers import LeaveSerializer, PerformanceReviewSerializer
from apps.hr.workspaces import build_hr_workspace


class LeaveViewSet(BaseModelViewSet):
    required_feature_key = "leave_requests"
    queryset = Leave.objects.select_related("staff", "approved_by")
    serializer_class = LeaveSerializer
    permission_classes = [IsStaffMember, TenantActivePermission]
    filterset_fields = ["staff", "status", "leave_type"]

class PerformanceReviewViewSet(BaseModelViewSet):
    required_feature_key = "performance_reviews"
    queryset = PerformanceReview.objects.select_related("staff", "reviewer")
    serializer_class = PerformanceReviewSerializer
    permission_classes = [IsStaffMember, TenantActivePermission]
    filterset_fields = ["staff", "status"]

class HRAnalyticsView(APIView):
    permission_classes = [IsAuthenticated, IsStaffMember, TenantActivePermission]

    def get(self, request):
        if request.user.tenant is None:
            return Response({"success": True, "data": {"summary": {}, "leave_by_type": [], "staff_by_status": []}})
        return Response({"success": True, "data": build_hr_analytics(tenant=request.user.tenant)})

class HRWorkspaceView(APIView):
    permission_classes = [IsAuthenticated, IsStaffMember, TenantActivePermission]

    def get(self, request):
        if request.user.tenant is None:
            return Response({"success": True, "data": {"counts": {}, "queues": {}, "quick_links": []}})
        return Response({
            "success": True,
            "data": build_hr_workspace(tenant=request.user.tenant, user=request.user),
        })
