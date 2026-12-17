"""Library models."""
from decimal import Decimal

from django.db import models
from django.db.models import Q
from apps.core.models import BaseModel


class LibraryPolicy(BaseModel):
    """School-specific circulation rules. Zero fine rate disables overdue fines."""
    max_books_per_student = models.PositiveSmallIntegerField(default=3)
    max_books_per_staff = models.PositiveSmallIntegerField(default=5)
    loan_days = models.PositiveSmallIntegerField(default=14)
    renewal_days = models.PositiveSmallIntegerField(default=14)
    max_renewals = models.PositiveSmallIntegerField(default=2)
    overdue_fine_per_day = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("500.00"))
    reservation_days = models.PositiveSmallIntegerField(default=3)
    reservations_enabled = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant"], name="uniq_library_policy_tenant")]


class BookLocation(BaseModel):
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=30, blank=True)
    section = models.CharField(max_length=80, blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["tenant", "code"], condition=~Q(code=""), name="uniq_library_location_code")]


class LibraryAcquisition(BaseModel):
    SOURCE_CHOICES = [("purchase", "Purchase"), ("donation", "Donation"), ("transfer", "Transfer"), ("other", "Other")]
    supplier = models.ForeignKey("BookSupplier", on_delete=models.SET_NULL, null=True, blank=True, related_name="acquisitions")
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default="purchase")
    reference = models.CharField(max_length=100, blank=True)
    received_date = models.DateField()
    total_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-received_date"]


class LibraryAcquisitionLine(BaseModel):
    acquisition = models.ForeignKey(LibraryAcquisition, on_delete=models.CASCADE, related_name="lines")
    book = models.ForeignKey("Book", on_delete=models.PROTECT, related_name="acquisition_lines")
    quantity = models.PositiveSmallIntegerField()
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0"))
    condition = models.CharField(max_length=20, default="good", choices=[("new", "New"), ("good", "Good"), ("fair", "Fair"), ("poor", "Poor")])
    location = models.ForeignKey("BookLocation", on_delete=models.SET_NULL, null=True, blank=True, related_name="acquisition_lines")


class BookCopyEvent(BaseModel):
    copy = models.ForeignKey("BookCopy", on_delete=models.PROTECT, related_name="events")
    previous_status = models.CharField(max_length=20, blank=True)
    new_status = models.CharField(max_length=20)
    reason = models.TextField()

    class Meta:
        ordering = ["-created_at"]


class Book(BaseModel):
    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255)
    isbn = models.CharField(max_length=20, blank=True, db_index=True)
    category = models.CharField(max_length=100, blank=True)
    publisher = models.CharField(max_length=255, blank=True)
    publication_year = models.PositiveIntegerField(null=True, blank=True)
    total_copies = models.PositiveIntegerField(default=1)
    available_copies = models.PositiveIntegerField(default=1)
    shelf_location = models.CharField(max_length=50, blank=True)
    cover_image = models.ImageField(upload_to="library/", blank=True, null=True)
    book_category = models.ForeignKey("BookCategory", on_delete=models.SET_NULL, related_name="books", null=True, blank=True)
    supplier = models.ForeignKey("BookSupplier", on_delete=models.SET_NULL, related_name="books", null=True, blank=True)
    subtitle = models.CharField(max_length=255, blank=True)
    edition = models.CharField(max_length=80, blank=True)
    language = models.CharField(max_length=80, blank=True)
    subject = models.CharField(max_length=120, blank=True)
    description = models.TextField(blank=True)
    classification_number = models.CharField(max_length=80, blank=True, db_index=True)
    resource_type = models.CharField(max_length=30, default="book", choices=[
        ("book", "Book"), ("textbook", "Textbook"), ("reference", "Reference"),
        ("journal", "Journal"), ("magazine", "Magazine"), ("newspaper", "Newspaper"),
        ("digital", "Digital resource"), ("other", "Other"),
    ])

    class Meta:
        ordering = ["title"]
        indexes = [models.Index(fields=["tenant", "isbn"])]

class BorrowRecord(BaseModel):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="borrow_records")
    copy = models.ForeignKey("BookCopy", on_delete=models.SET_NULL, null=True, blank=True, related_name="borrow_records")
    borrower_type = models.CharField(max_length=20, choices=[("student", "Student"), ("staff", "Staff")], default="student")
    student = models.ForeignKey("students.Student", on_delete=models.CASCADE, related_name="borrowed_books", null=True, blank=True)
    staff = models.ForeignKey("staff.Staff", on_delete=models.CASCADE, related_name="borrowed_books", null=True, blank=True)
    borrowed_date = models.DateField()
    due_date = models.DateField()
    returned_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=[("borrowed","Borrowed"),("returned","Returned"),("overdue","Overdue"),("lost","Lost")], default="borrowed")
    renewal_count = models.PositiveSmallIntegerField(default=0)
    fine_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-borrowed_date"]
        indexes = [models.Index(fields=["tenant", "status", "due_date"])]


class BookCopy(BaseModel):
    STATUS_CHOICES = [
        ("available", "Available"), ("borrowed", "Borrowed"), ("lost", "Lost"),
        ("damaged", "Damaged"), ("withdrawn", "Withdrawn"),
    ]
    CONDITION_CHOICES = [("new", "New"), ("good", "Good"), ("fair", "Fair"), ("poor", "Poor"), ("damaged", "Damaged")]
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="copies")
    accession_number = models.CharField(max_length=64)
    location = models.ForeignKey(BookLocation, on_delete=models.SET_NULL, null=True, blank=True, related_name="copies")
    shelf_location = models.CharField(max_length=80, blank=True)
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES, default="good")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="available", db_index=True)
    acquisition = models.ForeignKey(LibraryAcquisition, on_delete=models.SET_NULL, null=True, blank=True, related_name="copies")
    acquired_date = models.DateField(null=True, blank=True)
    acquisition_cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["book__title", "accession_number"]
        constraints = [models.UniqueConstraint(fields=["tenant", "accession_number"], name="uniq_library_accession_tenant")]
        indexes = [models.Index(fields=["tenant", "status"]), models.Index(fields=["tenant", "book", "status"])]

class BookCategory(BaseModel):
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=30, blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "Book categories"
        ordering = ["name"]


class BookSupplier(BaseModel):
    name = models.CharField(max_length=255)
    contact_person = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]


class BookReservation(BaseModel):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="reservations")
    borrower_type = models.CharField(max_length=20, choices=[("student", "Student"), ("staff", "Staff")], default="student")
    student = models.ForeignKey("students.Student", on_delete=models.CASCADE, related_name="book_reservations", null=True, blank=True)
    staff = models.ForeignKey("staff.Staff", on_delete=models.CASCADE, related_name="book_reservations", null=True, blank=True)
    reserved_date = models.DateField()
    expires_date = models.DateField()
    status = models.CharField(max_length=20, choices=[("pending", "Pending"), ("fulfilled", "Fulfilled"), ("cancelled", "Cancelled"), ("expired", "Expired")], default="pending")
    notes = models.TextField(blank=True)
    fulfilled_borrow = models.ForeignKey("BorrowRecord", on_delete=models.SET_NULL, related_name="reservations", null=True, blank=True)

    class Meta:
        ordering = ["-reserved_date"]


class LibraryFine(BaseModel):
    borrow_record = models.ForeignKey("BorrowRecord", on_delete=models.CASCADE, related_name="fines")
    student = models.ForeignKey("students.Student", on_delete=models.CASCADE, related_name="library_fines", null=True, blank=True)
    staff = models.ForeignKey("staff.Staff", on_delete=models.CASCADE, related_name="library_fines", null=True, blank=True)
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    status = models.CharField(max_length=20, choices=[("pending", "Pending"), ("paid", "Paid"), ("waived", "Waived")], default="pending")
    paid_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    payment_reference = models.CharField(max_length=100, blank=True, help_text="School receipt/reference for an externally received payment.")
    adjustment_reason = models.TextField(blank=True)
    settled_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="settled_library_fines")

    class Meta:
        ordering = ["-created_at"]
