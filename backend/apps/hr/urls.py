from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.hr.report_views import HRReportsView
from apps.hr.views import (
    EmploymentHistoryViewSet, HRAnalyticsView, HRWorkspaceView, LeaveApprovalQueueView,
    LeaveBalanceViewSet, LeaveBulkWorkflowView, LeaveTypeViewSet, LeaveViewSet,
    PerformanceReviewViewSet, PositionViewSet, StaffContractViewSet,
    StaffDisciplineViewSet, StaffDocumentViewSet, StaffQualificationViewSet,
    WorkScheduleViewSet,
)

router = DefaultRouter()
router.register("leaves", LeaveViewSet, basename="leave")
router.register("performance-reviews", PerformanceReviewViewSet, basename="performance-review")
router.register("leave-types", LeaveTypeViewSet, basename="leave-type")
router.register("positions", PositionViewSet, basename="hr-position")
router.register("contracts", StaffContractViewSet, basename="staff-contract")
router.register("discipline", StaffDisciplineViewSet, basename="staff-discipline")
router.register("documents", StaffDocumentViewSet, basename="staff-document")
router.register("qualifications", StaffQualificationViewSet, basename="staff-qualification")
router.register("work-schedules", WorkScheduleViewSet, basename="work-schedule")
router.register("leave-balances", LeaveBalanceViewSet, basename="leave-balance")
router.register("employment-history", EmploymentHistoryViewSet, basename="employment-history")

urlpatterns = [
    path("analytics/", HRAnalyticsView.as_view(), name="hr-analytics"),
    path("workspace/", HRWorkspaceView.as_view(), name="hr-workspace"),
    path("approval-queue/", LeaveApprovalQueueView.as_view(), name="hr-leave-approval-queue"),
    path("workflow/bulk/", LeaveBulkWorkflowView.as_view(), name="hr-leave-bulk-workflow"),
    path("reports/", HRReportsView.as_view(), name="hr-reports"),
    path("", include(router.urls)),
]
