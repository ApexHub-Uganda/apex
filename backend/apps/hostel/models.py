"""Hostel models."""
from django.db import models
from apps.core.models import BaseModel

class Hostel(BaseModel):
    name = models.CharField(max_length=100)
    gender = models.CharField(max_length=10, choices=[("male","Male"),("female","Female"),("mixed","Mixed")])
    warden = models.ForeignKey("staff.Staff", on_delete=models.SET_NULL, null=True, blank=True, related_name="managed_hostels")
    address = models.TextField(blank=True)
    county = models.CharField(max_length=100, blank=True)
    contact_phone = models.CharField(max_length=20, blank=True)
    monthly_fee = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    total_rooms = models.PositiveIntegerField(default=0)
    capacity = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["name"]

class Room(BaseModel):
    hostel = models.ForeignKey(Hostel, on_delete=models.CASCADE, related_name="rooms")
    room_number = models.CharField(max_length=20)
    floor = models.PositiveSmallIntegerField(default=1)
    capacity = models.PositiveIntegerField(default=4)
    occupied = models.PositiveIntegerField(default=0)
    room_type = models.CharField(max_length=20, choices=[("single","Single"),("double","Double"),("dormitory","Dormitory")], default="dormitory")
    is_available = models.BooleanField(default=True)

    class Meta:
        unique_together = [("tenant", "hostel", "room_number")]
        ordering = ["hostel", "room_number"]

class Allocation(BaseModel):
    student = models.ForeignKey("students.Student", on_delete=models.CASCADE, related_name="hostel_allocations")
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="allocations")
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=[("pending","Pending"),("active","Active"),("checked_in","Checked In"),("checked_out","Checked Out"),("vacated","Vacated")], default="active")
    bed_number = models.CharField(max_length=10, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-start_date"]

class HostelDiscipline(BaseModel):
    hostel = models.ForeignKey(Hostel, on_delete=models.CASCADE, related_name="discipline_records")
    allocation = models.ForeignKey("Allocation", on_delete=models.SET_NULL, related_name="discipline_records", null=True, blank=True)
    student = models.ForeignKey("students.Student", on_delete=models.CASCADE, related_name="hostel_discipline_records")
    recorded_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, related_name="recorded_hostel_discipline", null=True, blank=True)
    incident_date = models.DateField()
    description = models.TextField()
    action_taken = models.TextField(blank=True)
    severity = models.CharField(max_length=20, choices=[("minor", "Minor"), ("moderate", "Moderate"), ("major", "Major")], default="minor")
    status = models.CharField(max_length=20, choices=[("open", "Open"), ("resolved", "Resolved"), ("escalated", "Escalated")], default="open")

    class Meta:
        ordering = ["-incident_date"]


class HostelInventory(BaseModel):
    hostel = models.ForeignKey(Hostel, on_delete=models.CASCADE, related_name="inventory_items")
    item_name = models.CharField(max_length=120)
    category = models.CharField(max_length=60, blank=True)
    quantity = models.PositiveIntegerField(default=0)
    unit = models.CharField(max_length=20, default="pcs")
    condition_notes = models.TextField(blank=True)
    last_audited = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name_plural = "Hostel inventory items"
        ordering = ["hostel", "item_name"]


class HostelMaintenance(BaseModel):
    hostel = models.ForeignKey(Hostel, on_delete=models.CASCADE, related_name="maintenance_requests")
    room = models.ForeignKey(Room, on_delete=models.SET_NULL, related_name="maintenance_requests", null=True, blank=True)
    assigned_to = models.ForeignKey("staff.Staff", on_delete=models.SET_NULL, related_name="assigned_hostel_maintenance", null=True, blank=True)
    reported_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, related_name="reported_hostel_maintenance", null=True, blank=True)
    title = models.CharField(max_length=200)
    description = models.TextField()
    priority = models.CharField(max_length=20, choices=[("low", "Low"), ("medium", "Medium"), ("high", "High"), ("urgent", "Urgent")], default="medium")
    status = models.CharField(max_length=20, choices=[("reported", "Reported"), ("in_progress", "In Progress"), ("completed", "Completed"), ("cancelled", "Cancelled")], default="reported")
    reported_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-reported_at"]


class HostelVisitor(BaseModel):
    hostel = models.ForeignKey(Hostel, on_delete=models.CASCADE, related_name="visitors")
    student = models.ForeignKey("students.Student", on_delete=models.SET_NULL, related_name="hostel_visitors", null=True, blank=True)
    recorded_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, related_name="recorded_hostel_visitors", null=True, blank=True)
    visitor_name = models.CharField(max_length=120)
    visitor_phone = models.CharField(max_length=20, blank=True)
    id_number = models.CharField(max_length=50, blank=True)
    purpose = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=[("checked_in", "Checked In"), ("checked_out", "Checked Out")], default="checked_in")
    check_in_time = models.DateTimeField(auto_now_add=True)
    check_out_time = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-check_in_time"]


class HostelFee(BaseModel):
    hostel = models.ForeignKey(Hostel, on_delete=models.CASCADE, related_name="fees")
    student = models.ForeignKey("students.Student", on_delete=models.CASCADE, related_name="hostel_fees")
    term = models.ForeignKey("academics.Term", on_delete=models.CASCADE, related_name="hostel_fees")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    due_date = models.DateField()
    status = models.CharField(max_length=20, choices=[("pending", "Pending"), ("partial", "Partial"), ("paid", "Paid"), ("overdue", "Overdue")], default="pending")
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-due_date"]
        unique_together = [("tenant", "hostel", "student", "term")]
