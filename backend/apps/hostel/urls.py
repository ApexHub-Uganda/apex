from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.hostel.report_views import HostelReportsView
from apps.hostel.views import AllocationViewSet, HostelViewSet, HostelWorkspaceView, RoomViewSet

router = DefaultRouter()
router.register("rooms", RoomViewSet, basename="room")
router.register("allocations", AllocationViewSet, basename="allocation")
router.register("", HostelViewSet, basename="hostel")

urlpatterns = [
    path("workspace/", HostelWorkspaceView.as_view(), name="hostel-workspace"),
    path("reports/", HostelReportsView.as_view(), name="hostel-reports"),
    path("", include(router.urls)),
]
