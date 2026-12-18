from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.library.report_views import LibraryReportsView
from apps.library.views import (
    BookCategoryViewSet, BookCopyViewSet, BookLocationViewSet, BookReservationViewSet,
    BookSupplierViewSet, BookViewSet, BorrowRecordViewSet, LibraryAcquisitionLineViewSet, LibraryAcquisitionViewSet,
    LibraryFineViewSet, LibraryPolicyView, LibraryWorkspaceView,
)

router = DefaultRouter()
router.register("books", BookViewSet, basename="book")
router.register("copies", BookCopyViewSet, basename="book-copy")
router.register("borrows", BorrowRecordViewSet, basename="borrow")
router.register("categories", BookCategoryViewSet, basename="book-category")
router.register("suppliers", BookSupplierViewSet, basename="book-supplier")
router.register("locations", BookLocationViewSet, basename="book-location")
router.register("reservations", BookReservationViewSet, basename="book-reservation")
router.register("library-fines", LibraryFineViewSet, basename="library-fine")
router.register("acquisitions", LibraryAcquisitionViewSet, basename="library-acquisition")
router.register("acquisition-lines", LibraryAcquisitionLineViewSet, basename="library-acquisition-line")

urlpatterns = [
    path("workspace/", LibraryWorkspaceView.as_view(), name="library-workspace"),
    path("policy/", LibraryPolicyView.as_view(), name="library-policy"),
    path("reports/", LibraryReportsView.as_view(), name="library-reports"),
    path("", include(router.urls)),
]
