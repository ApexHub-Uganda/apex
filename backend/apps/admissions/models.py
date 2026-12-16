"""Admission applications and vacancy advertising."""
from __future__ import annotations

import hashlib
import os
import uuid

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


def _private_admission_storage():
    return FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)


def private_admission_upload_path(instance, filename):
    extension = os.path.splitext(filename)[1].lower()
    return f"admissions/{instance.tenant_id}/{instance.application_id}/{uuid.uuid4().hex}{extension}"


class ApplicantAccount(models.Model):
    """Platform-level guardian identity used across independent school applications."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_login_at = models.DateTimeField(null=True, blank=True)

    @property
    def is_authenticated(self) -> bool:
        return True

    @property
    def is_anonymous(self) -> bool:
        return False

    @classmethod
    def normalize_email(cls, email: str) -> str:
        return (email or "").strip().lower()


class ApplicantVerificationCode(models.Model):
    """Single-use email OTP. Only a password hash of the code is stored."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(db_index=True)
    code_hash = models.CharField(max_length=256)
    expires_at = models.DateTimeField(db_index=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    consumed_at = models.DateTimeField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["email", "created_at"])]


class ApplicantSession(models.Model):
    """Opaque bearer session; the raw token is only returned once to the applicant."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    applicant = models.ForeignKey(ApplicantAccount, on_delete=models.CASCADE, related_name="sessions")
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField(db_index=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @staticmethod
    def digest(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()


class AdmissionIntake(BaseModel):
    """A school's application period, optionally shared by multiple vacancies."""

    STATUS_CHOICES = [("draft", "Draft"), ("open", "Open"), ("closed", "Closed"), ("archived", "Archived")]
    name = models.CharField(max_length=150)
    academic_year = models.ForeignKey(
        "academics.AcademicYear", on_delete=models.PROTECT, related_name="admission_intakes",
    )
    opens_at = models.DateTimeField(null=True, blank=True)
    closes_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="draft", db_index=True)
    campuses = models.ManyToManyField("tenants.Campus", blank=True, related_name="admission_intakes")

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["tenant", "status", "closes_at"])]

    @property
    def accepts_applications(self) -> bool:
        now = timezone.now()
        return bool(
            self.status == "open"
            and (self.opens_at is None or self.opens_at <= now)
            and (self.closes_at is None or self.closes_at >= now)
        )


class AdmissionFormVersion(BaseModel):
    """Versioned, declarative application form attached to a published vacancy."""

    vacancy = models.ForeignKey("admissions.AdmissionVacancy", on_delete=models.CASCADE, related_name="form_versions")
    version = models.PositiveIntegerField()
    fields = models.JSONField(default=list, blank=True)
    required_documents = models.JSONField(default=list, blank=True)
    eligibility_rules = models.JSONField(default=dict, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)
    retired_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-version"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "vacancy", "version"], name="uniq_tenant_vacancy_form_version"),
        ]
        indexes = [models.Index(fields=["tenant", "vacancy", "published_at"])]

    @property
    def is_published(self) -> bool:
        return self.published_at is not None and self.retired_at is None


class AdmissionVacancy(BaseModel):
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    grade_levels = models.CharField(
        max_length=255,
        blank=True,
        help_text="Comma-separated grade levels, e.g. Grade 1, Grade 2",
    )
    school_class = models.ForeignKey(
        "academics.Class",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="admission_vacancies",
    )
    academic_year = models.ForeignKey(
        "academics.AcademicYear",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="admission_vacancies",
    )
    admission_intake = models.ForeignKey(
        "admissions.AdmissionIntake", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="vacancies",
    )
    campuses = models.ManyToManyField("tenants.Campus", blank=True, related_name="admission_vacancies")
    openings_count = models.PositiveIntegerField(default=1)
    filled_count = models.PositiveIntegerField(default=0)
    reserved_count = models.PositiveIntegerField(default=0)
    application_deadline = models.DateField(null=True, blank=True)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    is_published = models.BooleanField(default=False, db_index=True)
    show_on_landing = models.BooleanField(default=False)
    show_on_parent_portal = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "admission vacancies"

    @property
    def remaining_openings(self) -> int:
        return max(0, self.openings_count - self.filled_count - self.reserved_count)

    @property
    def is_open(self) -> bool:
        if not self.is_active or not self.is_published:
            return False
        if self.remaining_openings <= 0:
            return False
        if self.admission_intake_id and not self.admission_intake.accepts_applications:
            return False
        if self.application_deadline:
            from django.utils import timezone

            return self.application_deadline >= timezone.now().date()
        return True


class AdmissionApplication(BaseModel):
    first_name = models.CharField(max_length=100, blank=True)
    middle_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(
        max_length=10,
        choices=[("male", "Male"), ("female", "Female"), ("other", "Other")],
        blank=True,
    )
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)

    parent_name = models.CharField(max_length=200, blank=True)
    parent_email = models.EmailField(blank=True)
    parent_phone = models.CharField(max_length=20, blank=True)
    parent_relationship = models.CharField(
        max_length=30,
        choices=[
            ("father", "Father"),
            ("mother", "Mother"),
            ("guardian", "Guardian"),
            ("sponsor", "Sponsor"),
            ("other", "Other"),
        ],
        blank=True,
        default="guardian",
    )

    vacancy = models.ForeignKey(
        AdmissionVacancy,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="applications",
    )
    grade_applied = models.CharField(max_length=50, blank=True)
    previous_school = models.CharField(max_length=255, blank=True)
    application_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=[
            ("pending", "Pending"),
            ("under_review", "Under Review"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
            ("waitlisted", "Waitlisted"),
            ("admitted", "Admitted"),
            ("draft", "Draft"),
            ("info_requested", "Information Requested"),
            ("withdrawn", "Withdrawn"),
        ],
        default="pending",
        db_index=True,
    )
    notes = models.TextField(blank=True)
    documents = models.JSONField(default=list, blank=True)
    applicant = models.ForeignKey(
        ApplicantAccount, on_delete=models.SET_NULL, null=True, blank=True, related_name="applications",
    )
    admission_intake = models.ForeignKey(
        AdmissionIntake, on_delete=models.SET_NULL, null=True, blank=True, related_name="applications",
    )
    form_version = models.ForeignKey(
        AdmissionFormVersion, on_delete=models.SET_NULL, null=True, blank=True, related_name="applications",
    )
    campus = models.ForeignKey(
        "tenants.Campus", on_delete=models.SET_NULL, null=True, blank=True, related_name="admission_applications",
    )
    answers = models.JSONField(default=dict, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    duplicate_flag = models.BooleanField(default=False, db_index=True)

    student = models.ForeignKey(
        "students.Student",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="admission_applications",
    )
    admission_date = models.DateField(null=True, blank=True)
    admitted_class = models.ForeignKey(
        "academics.Class",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="admitted_applications",
    )

    class Meta:
        ordering = ["-application_date", "-created_at"]
        indexes = [
            models.Index(fields=["tenant", "status", "created_at"]),
            models.Index(fields=["tenant", "admission_intake", "status"]),
            models.Index(fields=["applicant", "created_at"]),
        ]

    @property
    def full_name(self) -> str:
        parts = [self.first_name, self.middle_name, self.last_name]
        return " ".join(p for p in parts if p).strip()


class ApplicationDocument(BaseModel):
    STATUS_CHOICES = [("pending", "Pending"), ("accepted", "Accepted"), ("rejected", "Rejected")]

    application = models.ForeignKey(AdmissionApplication, on_delete=models.CASCADE, related_name="uploaded_documents")
    file = models.FileField(upload_to=private_admission_upload_path, storage=_private_admission_storage)
    category = models.CharField(max_length=80)
    original_name = models.CharField(max_length=255)
    content_type = models.CharField(max_length=100)
    file_size = models.PositiveIntegerField()
    sha256 = models.CharField(max_length=64)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="pending")
    reviewer_note = models.CharField(max_length=500, blank=True)

    class Meta:
        indexes = [models.Index(fields=["tenant", "application", "created_at"])]


class ApplicationEvent(BaseModel):
    VISIBILITY_CHOICES = [("applicant", "Applicant"), ("staff", "Staff only")]

    application = models.ForeignKey(AdmissionApplication, on_delete=models.CASCADE, related_name="events")
    actor_applicant = models.ForeignKey(
        ApplicantAccount, on_delete=models.SET_NULL, null=True, blank=True, related_name="application_events",
    )
    action = models.CharField(max_length=40)
    from_status = models.CharField(max_length=20, blank=True)
    to_status = models.CharField(max_length=20, blank=True)
    visibility = models.CharField(max_length=12, choices=VISIBILITY_CHOICES, default="staff")
    message = models.TextField(blank=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [models.Index(fields=["tenant", "application", "created_at"])]
