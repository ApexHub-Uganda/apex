from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsStaffMember, TenantActivePermission
from apps.core.views import BaseModelViewSet
from apps.library.models import Book, BorrowRecord
from apps.library.serializers import BookSerializer, BorrowRecordSerializer
from apps.library.workspaces import build_library_workspace


class LibraryWorkspaceView(APIView):
    permission_classes = [IsAuthenticated, IsStaffMember, TenantActivePermission]

    def get(self, request):
        if request.user.tenant is None:
            return Response({"success": True, "data": {"counts": {}, "queues": {}, "quick_links": []}})
        return Response({
            "success": True,
            "data": build_library_workspace(tenant=request.user.tenant, user=request.user),
        })


class BookViewSet(BaseModelViewSet):
    required_feature_key = "library_management"
    queryset = Book.objects.all()
    serializer_class = BookSerializer
    permission_classes = [IsStaffMember, TenantActivePermission]
    search_fields = ["title", "author", "isbn"]
    filterset_fields = ["category"]

class BorrowRecordViewSet(BaseModelViewSet):
    required_feature_key = "borrowing"
    queryset = BorrowRecord.objects.select_related("book", "student")
    serializer_class = BorrowRecordSerializer
    permission_classes = [IsStaffMember, TenantActivePermission]
    filterset_fields = ["status", "student", "book"]
