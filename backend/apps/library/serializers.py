from rest_framework import serializers

from apps.library.models import (
    Book, BookCategory, BookCopy, BookLocation, BookReservation, BookSupplier,
    BorrowRecord, LibraryAcquisition, LibraryAcquisitionLine, LibraryFine, LibraryPolicy,
)


class TenantValidatedSerializer(serializers.ModelSerializer):
    """Validate related school records at the API boundary; UUIDs do not grant access."""

    def _check_tenant(self, value, label):
        request = self.context.get("request")
        tenant_id = getattr(getattr(request, "user", None), "tenant_id", None)
        if value is not None and tenant_id and getattr(value, "tenant_id", None) != tenant_id:
            raise serializers.ValidationError(f"{label} must belong to your school.")
        return value


class BookSerializer(TenantValidatedSerializer):
    total_copies = serializers.IntegerField(min_value=1, required=False)
    class Meta:
        model = Book
        fields = "__all__"
        read_only_fields = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted", "available_copies"]

    def validate_book_category(self, value):
        return self._check_tenant(value, "Category")

    def validate_supplier(self, value):
        return self._check_tenant(value, "Supplier")

    def validate_total_copies(self, value):
        if self.instance is not None:
            raise serializers.ValidationError("Add or retire individual copies from the copy inventory.")
        return value


class BookCopySerializer(TenantValidatedSerializer):
    book_title = serializers.CharField(source="book.title", read_only=True)
    location_name = serializers.CharField(source="location.name", read_only=True, default="")

    class Meta:
        model = BookCopy
        fields = "__all__"
        read_only_fields = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted", "status"]

    def validate_book(self, value):
        return self._check_tenant(value, "Book")

    def validate_location(self, value):
        return self._check_tenant(value, "Location")

    def validate_acquisition(self, value):
        return self._check_tenant(value, "Acquisition")


class BorrowRecordSerializer(TenantValidatedSerializer):
    book_title = serializers.CharField(source="book.title", read_only=True)
    borrower_name = serializers.SerializerMethodField()
    copy_accession = serializers.CharField(source="copy.accession_number", read_only=True, default="")

    class Meta:
        model = BorrowRecord
        fields = "__all__"
        read_only_fields = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted", "status", "returned_date", "renewal_count", "fine_amount", "copy"]
        extra_kwargs = {
            "borrowed_date": {"required": False},
            "due_date": {"required": False},
            "staff": {"required": False, "allow_null": True},
            "student": {"required": False, "allow_null": True},
            "notes": {"required": False, "allow_blank": True},
        }

    def get_borrower_name(self, obj):
        if obj.student_id:
            return obj.student.full_name
        if obj.staff_id:
            return obj.staff.full_name
        return ""

    def validate_book(self, value):
        return self._check_tenant(value, "Book")

    def validate_student(self, value):
        return self._check_tenant(value, "Student")

    def validate_staff(self, value):
        return self._check_tenant(value, "Staff member")

    def validate(self, attrs):
        request = self.context.get("request")
        tenant_id = getattr(getattr(request, "user", None), "tenant_id", None)
        borrower_type = attrs.get("borrower_type", getattr(self.instance, "borrower_type", "student"))
        student = attrs.get("student", getattr(self.instance, "student", None))
        staff = attrs.get("staff", getattr(self.instance, "staff", None))
        if (borrower_type == "student" and (student is None or staff is not None)) or (borrower_type == "staff" and (staff is None or student is not None)):
            raise serializers.ValidationError("Select exactly one borrower matching the borrower type.")
        for related in (student, staff):
            if related is not None and tenant_id and related.tenant_id != tenant_id:
                raise serializers.ValidationError("Borrower must belong to your school.")
        return attrs


class BookCategorySerializer(TenantValidatedSerializer):
    class Meta:
        model = BookCategory
        fields = "__all__"
        read_only_fields = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted"]


class BookSupplierSerializer(TenantValidatedSerializer):
    class Meta:
        model = BookSupplier
        fields = "__all__"
        read_only_fields = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted"]


class BookLocationSerializer(TenantValidatedSerializer):
    class Meta:
        model = BookLocation
        fields = "__all__"
        read_only_fields = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted"]


class LibraryPolicySerializer(TenantValidatedSerializer):
    class Meta:
        model = LibraryPolicy
        fields = "__all__"
        read_only_fields = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted"]

    def validate(self, attrs):
        data = super().validate(attrs)
        for key in ("max_books_per_student", "max_books_per_staff", "loan_days", "renewal_days", "reservation_days"):
            value = attrs.get(key, getattr(self.instance, key, 0) if self.instance else 0)
            if value < 1:
                raise serializers.ValidationError({key: "Must be at least one."})
        fine_rate = attrs.get("overdue_fine_per_day", getattr(self.instance, "overdue_fine_per_day", 0) if self.instance else 0)
        if fine_rate < 0:
            raise serializers.ValidationError({"overdue_fine_per_day": "Cannot be negative."})
        return data


class BookReservationSerializer(TenantValidatedSerializer):
    borrower_name = serializers.SerializerMethodField()

    class Meta:
        model = BookReservation
        fields = "__all__"
        read_only_fields = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted", "status", "fulfilled_borrow"]
        extra_kwargs = {
            "reserved_date": {"required": False},
            "expires_date": {"required": False},
            "staff": {"required": False, "allow_null": True},
            "student": {"required": False, "allow_null": True},
            "notes": {"required": False, "allow_blank": True},
        }

    def get_borrower_name(self, obj):
        if obj.student_id:
            return obj.student.full_name
        if obj.staff_id:
            return obj.staff.full_name
        return ""

    def validate_book(self, value):
        return self._check_tenant(value, "Book")

    def validate_student(self, value):
        return self._check_tenant(value, "Student")

    def validate_staff(self, value):
        return self._check_tenant(value, "Staff member")

    def validate(self, attrs):
        data = super().validate(attrs)
        kind = attrs.get("borrower_type", "student")
        student, staff = attrs.get("student"), attrs.get("staff")
        if (kind == "student" and (student is None or staff is not None)) or (kind == "staff" and (staff is None or student is not None)):
            raise serializers.ValidationError("Select exactly one borrower matching the borrower type.")
        return data


class LibraryFineSerializer(TenantValidatedSerializer):
    book_title = serializers.CharField(source="borrow_record.book.title", read_only=True)
    borrower_name = serializers.SerializerMethodField()
    class Meta:
        model = LibraryFine
        fields = "__all__"
        read_only_fields = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted", "status", "amount", "paid_date", "payment_reference", "settled_by", "adjustment_reason"]

    def get_borrower_name(self, obj):
        if obj.student_id:
            return obj.student.full_name
        if obj.staff_id:
            return obj.staff.full_name
        return ""

    def validate_borrow_record(self, value):
        return self._check_tenant(value, "Loan")


class LibraryAcquisitionSerializer(TenantValidatedSerializer):
    class Meta:
        model = LibraryAcquisition
        fields = "__all__"
        read_only_fields = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted"]

    def validate_supplier(self, value):
        return self._check_tenant(value, "Supplier")


class LibraryAcquisitionLineSerializer(TenantValidatedSerializer):
    class Meta:
        model = LibraryAcquisitionLine
        fields = "__all__"
        read_only_fields = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted"]

    def validate_acquisition(self, value):
        return self._check_tenant(value, "Acquisition")

    def validate_book(self, value):
        return self._check_tenant(value, "Book")

    def validate_location(self, value):
        return self._check_tenant(value, "Location")
