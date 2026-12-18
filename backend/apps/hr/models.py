"""HR models."""
from django.db import models
from apps.core.models import BaseModel


class LeaveType(BaseModel):
    """Tenant-configurable leave category retained by migration history."""
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=30, blank=True)
    description = models.TextField(blank=True)
    max_days_per_year = models.PositiveIntegerField(default=0, help_text="0 = unlimited")
    is_paid = models.BooleanField(default=True)
    requires_approval = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Leave type"
        verbose_name_plural = "Leave types"


class Position(BaseModel):
    title = models.CharField(max_length=120)
    code = models.CharField(max_length=30, blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    department = models.ForeignKey(
        "academics.Department", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="hr_positions",
    )

    class Meta:
        ordering = ["title"]


class StaffContract(BaseModel):
    CONTRACT_TYPES = [
        ("permanent", "Permanent"), ("fixed_term", "Fixed Term"),
        ("probation", "Probation"), ("contract", "Contract"),
    ]
    contract_type = models.CharField(max_length=20, choices=CONTRACT_TYPES, default="permanent")
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    salary_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default="UGX")
    status = models.CharField(
        max_length=20,
        choices=[("active", "Active"), ("expired", "Expired"), ("terminated", "Terminated")],
        default="active",
    )
    notes = models.TextField(blank=True)
    position = models.ForeignKey(
        "hr.Position", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="contracts",
    )
    staff = models.ForeignKey("staff.Staff", on_delete=models.CASCADE, related_name="contracts")

    class Meta:
        ordering = ["-start_date"]


class StaffDiscipline(BaseModel):
    incident_date = models.DateField()
    category = models.CharField(max_length=80)
    severity = models.CharField(
        max_length=20,
        choices=[("low", "Low"), ("medium", "Medium"), ("high", "High")],
        default="medium",
    )
    description = models.TextField()
    action_taken = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=[("closed", "Closed"), ("resolved", "Resolved"), ("open", "Open")],
        default="open",
    )
    recorded_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="recorded_discipline_cases",
    )
    staff = models.ForeignKey(
        "staff.Staff", on_delete=models.CASCADE, related_name="discipline_records",
    )

    class Meta:
        ordering = ["-incident_date"]
        verbose_name_plural = "Staff discipline records"


class StaffDocument(BaseModel):
    document_type = models.CharField(max_length=80)
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to="staff_documents/", null=True, blank=True)
    issue_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    staff = models.ForeignKey("staff.Staff", on_delete=models.CASCADE, related_name="documents")

    class Meta:
        ordering = ["-issue_date", "title"]


class StaffQualification(BaseModel):
    qualification_type = models.CharField(max_length=80)
    institution = models.CharField(max_length=200)
    field_of_study = models.CharField(max_length=120, blank=True)
    year_obtained = models.PositiveIntegerField(null=True, blank=True)
    certificate_number = models.CharField(max_length=80, blank=True)
    notes = models.TextField(blank=True)
    staff = models.ForeignKey(
        "staff.Staff", on_delete=models.CASCADE, related_name="qualifications",
    )

    class Meta:
        ordering = ["-year_obtained", "qualification_type"]


class WorkSchedule(BaseModel):
    DAYS = [
        ("monday", "Monday"), ("tuesday", "Tuesday"), ("wednesday", "Wednesday"),
        ("thursday", "Thursday"), ("friday", "Friday"), ("saturday", "Saturday"),
        ("sunday", "Sunday"),
    ]
    day_of_week = models.CharField(max_length=10, choices=DAYS)
    start_time = models.TimeField()
    end_time = models.TimeField()
    effective_from = models.DateField(null=True, blank=True)
    effective_to = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)
    staff = models.ForeignKey("staff.Staff", on_delete=models.CASCADE, related_name="work_schedules")

    class Meta:
        ordering = ["day_of_week", "start_time"]


class EmploymentHistory(BaseModel):
    """Auditable employment changes retained when the current Staff profile changes."""
    staff = models.ForeignKey("staff.Staff", on_delete=models.CASCADE, related_name="employment_history")
    effective_date = models.DateField()
    change_type = models.CharField(max_length=30, choices=[
        ("onboarded", "Onboarded"), ("department", "Department change"),
        ("promotion", "Promotion"), ("designation", "Designation change"), ("contract", "Contract change"),
        ("status", "Employment status change"), ("offboarded", "Offboarded"),
    ])
    previous_value = models.CharField(max_length=255, blank=True)
    new_value = models.CharField(max_length=255, blank=True)
    reason = models.TextField(blank=True)
    recorded_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="employment_changes_recorded")

    class Meta:
        ordering = ["-effective_date", "-created_at"]


class LeaveBalance(BaseModel):
    """Calendar-year leave balance for a configured leave type."""
    staff = models.ForeignKey("staff.Staff", on_delete=models.CASCADE, related_name="leave_balances")
    leave_type = models.ForeignKey(LeaveType, on_delete=models.CASCADE, related_name="balances")
    year = models.PositiveSmallIntegerField()
    allocated_days = models.PositiveSmallIntegerField(default=0)
    used_days = models.PositiveSmallIntegerField(default=0)
    adjusted_days = models.SmallIntegerField(default=0)

    class Meta:
        ordering = ["-year", "leave_type__name"]
        constraints = [models.UniqueConstraint(fields=["tenant", "staff", "leave_type", "year"], name="uniq_hr_leave_balance_year")]


class Leave(BaseModel):
    staff = models.ForeignKey("staff.Staff", on_delete=models.CASCADE, related_name="leaves")
    leave_type = models.CharField(max_length=20, choices=[("annual","Annual"),("sick","Sick"),("maternity","Maternity"),("paternity","Paternity"),("unpaid","Unpaid"),("other","Other")])
    start_date = models.DateField()
    end_date = models.DateField()
    days = models.PositiveIntegerField()
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=[("pending","Pending"),("approved","Approved"),("rejected","Rejected"),("cancelled","Cancelled")], default="pending")
    approved_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="approved_leaves")
    approval_date = models.DateField(null=True, blank=True)
    # These fields were added in hr.0002 and remain part of the approval workflow.
    rejection_reason = models.TextField(blank=True)
    leave_type_ref = models.ForeignKey(
        "hr.LeaveType", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="leaves",
    )

    class Meta:
        ordering = ["-start_date"]
        indexes = [models.Index(fields=["tenant", "staff", "status", "start_date", "end_date"])]

class PerformanceReview(BaseModel):
    staff = models.ForeignKey("staff.Staff", on_delete=models.CASCADE, related_name="performance_reviews")
    reviewer = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, related_name="conducted_reviews")
    review_period_start = models.DateField()
    review_period_end = models.DateField()
    overall_rating = models.DecimalField(max_digits=3, decimal_places=1)
    strengths = models.TextField(blank=True)
    areas_for_improvement = models.TextField(blank=True)
    goals = models.TextField(blank=True)
    comments = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=[("draft","Draft"),("submitted","Submitted"),("acknowledged","Acknowledged")], default="draft")
    submitted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-review_period_end"]
