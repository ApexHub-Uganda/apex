"""Library models."""
from django.db import models
from apps.core.models import BaseModel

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

    class Meta:
        ordering = ["title"]
        indexes = [models.Index(fields=["tenant", "isbn"])]

class BorrowRecord(BaseModel):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="borrow_records")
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

    class Meta:
        ordering = ["-created_at"]
