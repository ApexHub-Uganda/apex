from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsStaffMember, RequiresAnyFeature, RequiresFeature, TenantActivePermission
from apps.core.views import BaseModelViewSet
from apps.library.models import (
    Book, BookCategory, BookCopy, BookCopyEvent, BookLocation, BookReservation, BookSupplier,
    BorrowRecord, LibraryAcquisition, LibraryAcquisitionLine, LibraryFine, LibraryPolicy,
)
from apps.library.serializers import (
    BookCategorySerializer, BookCopySerializer, BookLocationSerializer, BookReservationSerializer,
    BookSerializer, BookSupplierSerializer, BorrowRecordSerializer, LibraryAcquisitionSerializer,
    LibraryAcquisitionLineSerializer, LibraryFineSerializer, LibraryPolicySerializer,
)
from apps.library.workflow import (
    LibraryWorkflowError, fulfill_reservation, issue_book, mark_fine_paid,
    renew_book, reserve_book, return_book, waive_fine,
)
from apps.library.workspaces import build_library_workspace


def _workflow_error(exc):
    code = status.HTTP_403_FORBIDDEN if exc.code.startswith("forbidden") else status.HTTP_400_BAD_REQUEST
    return Response({"success": False, "error": {"code": exc.code, "detail": exc.message}}, status=code)


class LibraryWorkspaceView(APIView):
    permission_classes = [IsAuthenticated, IsStaffMember, TenantActivePermission, RequiresFeature("librarian_workspace")]

    def get(self, request):
        if request.user.tenant is None:
            return Response({"success": True, "data": {"counts": {}, "queues": {}, "quick_links": []}})
        return Response({"success": True, "data": build_library_workspace(tenant=request.user.tenant, user=request.user)})


class LibraryPolicyView(APIView):
    permission_classes = [IsAuthenticated, IsStaffMember, TenantActivePermission]

    def get_permissions(self):
        return super().get_permissions() + [RequiresFeature("library_management")()]

    def get(self, request):
        if request.user.tenant_id is None:
            raise PermissionDenied("A school account is required to access library policy.")
        policy, _ = LibraryPolicy.objects.get_or_create(tenant=request.user.tenant)
        return Response({"success": True, "data": LibraryPolicySerializer(policy, context={"request": request}).data})

    def patch(self, request):
        return self._save(request, partial=True)

    def put(self, request):
        return self._save(request, partial=False)

    def _save(self, request, *, partial):
        if request.user.tenant_id is None:
            raise PermissionDenied("A school account is required to access library policy.")
        policy, _ = LibraryPolicy.objects.get_or_create(tenant=request.user.tenant)
        serializer = LibraryPolicySerializer(policy, data=request.data, partial=partial, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save(updated_by=request.user)
        return Response({"success": True, "data": serializer.data})


class BookViewSet(BaseModelViewSet):
    required_feature_key = "library_management"
    queryset = Book.objects.select_related("book_category", "supplier").prefetch_related("copies")
    serializer_class = BookSerializer
    permission_classes = [IsStaffMember, TenantActivePermission]
    search_fields = ["title", "subtitle", "author", "isbn", "publisher", "subject", "classification_number"]
    filterset_fields = ["category", "book_category", "resource_type"]
    ordering_fields = ["title", "author", "publication_year", "created_at"]

    @transaction.atomic
    def perform_create(self, serializer):
        super().perform_create(serializer)
        book = serializer.instance
        count = max(1, book.total_copies)
        BookCopy.objects.bulk_create([
            BookCopy(
                tenant=book.tenant,
                book=book,
                accession_number=f"{book.id.hex[:12].upper()}-{index + 1:04d}",
                shelf_location=book.shelf_location,
                created_by=self.request.user,
                updated_by=self.request.user,
            )
            for index in range(count)
        ])
        book.total_copies = count
        book.available_copies = count
        book.save(update_fields=["total_copies", "available_copies", "updated_at"])

    @action(detail=True, methods=["get"])
    def copies(self, request, pk=None):
        book = self.get_object()
        rows = BookCopy.objects.filter(tenant=request.user.tenant, book=book).select_related("location")
        return Response({"success": True, "data": BookCopySerializer(rows, many=True, context={"request": request}).data})


class BookCopyViewSet(BaseModelViewSet):
    required_feature_key = "library_management"
    queryset = BookCopy.objects.select_related("book", "location", "acquisition")
    serializer_class = BookCopySerializer
    permission_classes = [IsStaffMember, TenantActivePermission]
    search_fields = ["accession_number", "book__title", "shelf_location"]
    filterset_fields = ["book", "status", "condition", "location"]

    @transaction.atomic
    def perform_create(self, serializer):
        super().perform_create(serializer)
        book = Book.objects.select_for_update().get(pk=serializer.instance.book_id)
        book.total_copies += 1
        if serializer.instance.status == "available":
            book.available_copies += 1
        book.updated_by = self.request.user
        book.save(update_fields=["total_copies", "available_copies", "updated_by", "updated_at"])

    @transaction.atomic
    def perform_destroy(self, instance):
        if instance.status == "borrowed":
            from rest_framework.exceptions import ValidationError
            raise ValidationError("A checked-out copy cannot be archived.")
        book = Book.objects.select_for_update().get(pk=instance.book_id)
        book.total_copies = max(0, book.total_copies - 1)
        if instance.status == "available":
            book.available_copies = max(0, book.available_copies - 1)
        book.save(update_fields=["total_copies", "available_copies", "updated_at"])
        super().perform_destroy(instance)

    @action(detail=True, methods=["post"], url_path="adjust-status")
    @transaction.atomic
    def adjust_status(self, request, pk=None):
        from rest_framework.exceptions import ValidationError

        copy = BookCopy.objects.select_for_update().get(pk=self.get_object().pk)
        new_status = str(request.data.get("status", "")).strip()
        reason = str(request.data.get("reason", "")).strip()
        allowed = {"available", "lost", "damaged", "withdrawn"}
        if new_status not in allowed or not reason:
            raise ValidationError({"detail": "Choose a valid inventory status and provide an adjustment reason."})
        if copy.status == "borrowed":
            raise ValidationError({"detail": "A checked-out copy must be returned or marked lost through its active loan."})
        if copy.status == new_status:
            return Response({"success": True, "data": self.get_serializer(copy).data})
        previous = copy.status
        book = Book.objects.select_for_update().get(pk=copy.book_id)
        if previous == "available":
            book.available_copies = max(0, book.available_copies - 1)
        if new_status == "available" and previous != "available":
            book.available_copies += 1
        copy.status = new_status
        if "condition" in request.data and request.data["condition"] in dict(BookCopy.CONDITION_CHOICES):
            copy.condition = request.data["condition"]
        copy.updated_by = request.user
        copy.save(update_fields=["status", "condition", "updated_by", "updated_at"])
        BookCopyEvent.objects.create(
            tenant=request.user.tenant,
            copy=copy,
            previous_status=previous,
            new_status=new_status,
            reason=reason,
            created_by=request.user,
            updated_by=request.user,
        )
        book.save(update_fields=["available_copies", "updated_at"])
        return Response({"success": True, "data": self.get_serializer(copy).data})


class BorrowRecordViewSet(BaseModelViewSet):
    queryset = BorrowRecord.objects.select_related("book", "copy", "student", "staff")
    serializer_class = BorrowRecordSerializer
    permission_classes = [IsStaffMember, TenantActivePermission]
    filterset_fields = ["status", "student", "staff", "book", "borrower_type"]
    search_fields = ["book__title", "student__first_name", "student__last_name", "staff__first_name", "staff__last_name"]
    ordering_fields = ["borrowed_date", "due_date", "returned_date", "created_at"]

    def get_permissions(self):
        action_feature = {"create": "borrowing", "return_book": "returns", "renew": "borrowing", "mark_lost": "returns"}
        self.required_feature_key = action_feature.get(getattr(self, "action", ""), "borrowing")
        return super().get_permissions()

    def perform_create(self, serializer):
        data = serializer.validated_data
        try:
            record = issue_book(
                tenant=self.request.user.tenant,
                book=data["book"],
                user=self.request.user,
                borrower_type=data.get("borrower_type", "student"),
                student=data.get("student"),
                staff=data.get("staff"),
                borrowed_date=data.get("borrowed_date"),
                due_date=data.get("due_date"),
                notes=data.get("notes", ""),
            )
        except LibraryWorkflowError as exc:
            from rest_framework.exceptions import ValidationError
            raise ValidationError({"code": exc.code, "detail": exc.message}) from exc
        serializer.instance = record

    def update(self, request, *args, **kwargs):
        from rest_framework.exceptions import MethodNotAllowed
        raise MethodNotAllowed("PUT", detail="Loan records are changed through return, renew, or lost actions.")

    partial_update = update

    @action(detail=True, methods=["post"], url_path="return")
    def return_book(self, request, pk=None):
        record = self.get_object()
        try:
            result = return_book(borrow_record=record, user=request.user, condition=request.data.get("condition", "good"))
        except LibraryWorkflowError as exc:
            return _workflow_error(exc)
        return Response({"success": True, "data": self.get_serializer(result).data})

    @action(detail=True, methods=["post"])
    def renew(self, request, pk=None):
        record = self.get_object()
        try:
            result = renew_book(borrow_record=record, user=request.user)
        except LibraryWorkflowError as exc:
            return _workflow_error(exc)
        return Response({"success": True, "data": self.get_serializer(result).data})

    @action(detail=True, methods=["post"], url_path="mark-lost")
    @transaction.atomic
    def mark_lost(self, request, pk=None):
        record = BorrowRecord.objects.select_for_update().select_related("copy", "book").get(pk=self.get_object().pk)
        if record.status not in {"borrowed", "overdue"}:
            return Response({"success": False, "detail": "Only an active loan can be marked lost."}, status=400)
        record.status = "lost"
        record.updated_by = request.user
        record.save(update_fields=["status", "updated_by", "updated_at"])
        if record.copy_id:
            previous_copy_status = record.copy.status
            record.copy.status = "lost"
            record.copy.updated_by = request.user
            record.copy.save(update_fields=["status", "updated_by", "updated_at"])
            BookCopyEvent.objects.create(
                tenant=record.tenant,
                copy=record.copy,
                previous_status=previous_copy_status,
                new_status="lost",
                reason="Marked lost through the active loan workflow.",
                created_by=request.user,
                updated_by=request.user,
            )
        return Response({"success": True, "data": self.get_serializer(record).data})


class BookReservationViewSet(BaseModelViewSet):
    required_feature_key = "reservations"
    queryset = BookReservation.objects.select_related("book", "student", "staff", "fulfilled_borrow")
    serializer_class = BookReservationSerializer
    permission_classes = [IsStaffMember, TenantActivePermission]
    filterset_fields = ["status", "book", "student", "staff"]

    def get_permissions(self):
        self.required_feature_key = "borrowing" if getattr(self, "action", "") == "fulfill" else "reservations"
        return super().get_permissions()

    def perform_create(self, serializer):
        data = serializer.validated_data
        try:
            reservation = reserve_book(
                tenant=self.request.user.tenant, book=data["book"], user=self.request.user,
                borrower_type=data.get("borrower_type", "student"), student=data.get("student"), staff=data.get("staff"),
                reserved_date=data.get("reserved_date"), expires_date=data.get("expires_date"), notes=data.get("notes", ""),
            )
        except LibraryWorkflowError as exc:
            from rest_framework.exceptions import ValidationError
            raise ValidationError({"code": exc.code, "detail": exc.message}) from exc
        serializer.instance = reservation

    @action(detail=True, methods=["post"])
    def fulfill(self, request, pk=None):
        reservation = self.get_object()
        try:
            result = fulfill_reservation(reservation=reservation, user=request.user)
        except LibraryWorkflowError as exc:
            return _workflow_error(exc)
        return Response({"success": True, "data": BorrowRecordSerializer(result, context={"request": request}).data})

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        reservation = self.get_object()
        if reservation.status != "pending":
            return Response({"success": False, "detail": "Only pending reservations can be cancelled."}, status=400)
        reservation.status = "cancelled"
        reservation.updated_by = request.user
        reservation.save(update_fields=["status", "updated_by", "updated_at"])
        return Response({"success": True, "data": self.get_serializer(reservation).data})


class LibraryFineViewSet(BaseModelViewSet):
    required_feature_key = "library_fines"
    queryset = LibraryFine.objects.select_related("borrow_record", "student", "staff", "settled_by")
    serializer_class = LibraryFineSerializer
    permission_classes = [IsStaffMember, TenantActivePermission]
    filterset_fields = ["status", "student", "staff", "borrow_record"]

    def create(self, request, *args, **kwargs):
        from rest_framework.exceptions import MethodNotAllowed
        raise MethodNotAllowed("POST", detail="Fines are created by circulation workflows.")

    def update(self, request, *args, **kwargs):
        from rest_framework.exceptions import MethodNotAllowed
        raise MethodNotAllowed("PUT", detail="Fine state changes use the audited fine actions.")

    partial_update = update

    @action(detail=True, methods=["post"], url_path="mark-paid")
    def mark_paid(self, request, pk=None):
        fine = self.get_object()
        try:
            result = mark_fine_paid(fine=fine, user=request.user, payment_reference=request.data.get("payment_reference", ""))
        except LibraryWorkflowError as exc:
            return _workflow_error(exc)
        return Response({"success": True, "data": self.get_serializer(result).data})

    @action(detail=True, methods=["post"])
    def waive(self, request, pk=None):
        fine = self.get_object()
        try:
            result = waive_fine(fine=fine, user=request.user, reason=request.data.get("reason", ""))
        except LibraryWorkflowError as exc:
            return _workflow_error(exc)
        return Response({"success": True, "data": self.get_serializer(result).data})

    @action(detail=True, methods=["post"])
    def adjust(self, request, pk=None):
        fine = self.get_object()
        if fine.status != "pending":
            return Response({"success": False, "detail": "Only pending fines can be adjusted."}, status=400)
        reason = str(request.data.get("reason", "")).strip()
        amount = request.data.get("amount")
        if not reason or amount in (None, ""):
            return Response({"success": False, "detail": "Amount and adjustment reason are required."}, status=400)
        try:
            from decimal import Decimal, InvalidOperation
            updated_amount = Decimal(str(amount))
            if updated_amount < 0:
                raise InvalidOperation
        except (InvalidOperation, ValueError):
            return Response({"success": False, "detail": "Enter a valid non-negative amount."}, status=400)
        fine.amount = updated_amount
        fine.adjustment_reason = reason[:2000]
        fine.updated_by = request.user
        fine.save(update_fields=["amount", "adjustment_reason", "updated_by", "updated_at"])
        return Response({"success": True, "data": self.get_serializer(fine).data})


class BookCategoryViewSet(BaseModelViewSet):
    required_feature_key = "book_categories"
    queryset = BookCategory.objects.all()
    serializer_class = BookCategorySerializer
    permission_classes = [IsStaffMember, TenantActivePermission]
    search_fields = ["name", "code"]


class BookSupplierViewSet(BaseModelViewSet):
    required_feature_key = "book_suppliers"
    queryset = BookSupplier.objects.all()
    serializer_class = BookSupplierSerializer
    permission_classes = [IsStaffMember, TenantActivePermission]
    search_fields = ["name", "contact_person", "email"]


class BookLocationViewSet(BaseModelViewSet):
    required_feature_key = "library_management"
    queryset = BookLocation.objects.all()
    serializer_class = BookLocationSerializer
    permission_classes = [IsStaffMember, TenantActivePermission]
    search_fields = ["name", "code", "section"]


class LibraryAcquisitionViewSet(BaseModelViewSet):
    required_feature_key = None
    queryset = LibraryAcquisition.objects.select_related("supplier")
    serializer_class = LibraryAcquisitionSerializer
    permission_classes = [IsStaffMember, TenantActivePermission]
    filterset_fields = ["source", "received_date", "supplier"]

    def get_permissions(self):
        perms = [permission() for permission in self.permission_classes]
        perms.append(RequiresAnyFeature("library_management", "book_suppliers")())
        return perms


class LibraryAcquisitionLineViewSet(BaseModelViewSet):
    required_feature_key = None
    queryset = LibraryAcquisitionLine.objects.select_related("acquisition", "book", "location")
    serializer_class = LibraryAcquisitionLineSerializer
    permission_classes = [IsStaffMember, TenantActivePermission]
    http_method_names = ["get", "post", "head", "options"]
    filterset_fields = ["acquisition", "book", "condition", "location"]

    def get_permissions(self):
        perms = [permission() for permission in self.permission_classes]
        perms.append(RequiresAnyFeature("library_management", "book_suppliers")())
        return perms

    @transaction.atomic
    def perform_create(self, serializer):
        from rest_framework.exceptions import ValidationError

        data = serializer.validated_data
        acquisition = data["acquisition"]
        book = Book.objects.select_for_update().get(pk=data["book"].pk)
        if acquisition.tenant_id != self.request.user.tenant_id or book.tenant_id != self.request.user.tenant_id:
            raise ValidationError("Acquisition and book must belong to your school.")
        line = serializer.save()
        start = book.total_copies + 1
        quantity = line.quantity
        new_copies = [
            BookCopy(
                tenant=self.request.user.tenant,
                book=book,
                accession_number=f"{book.id.hex[:12].upper()}-{start + index:04d}",
                location=line.location,
                condition=line.condition,
                acquisition=acquisition,
                acquired_date=acquisition.received_date,
                acquisition_cost=line.unit_cost,
                shelf_location=book.shelf_location,
                created_by=self.request.user,
                updated_by=self.request.user,
            )
            for index in range(quantity)
        ]
        BookCopy.objects.bulk_create(new_copies)
        book.total_copies += quantity
        book.available_copies += quantity
        book.updated_by = self.request.user
        book.save(update_fields=["total_copies", "available_copies", "updated_by", "updated_at"])
