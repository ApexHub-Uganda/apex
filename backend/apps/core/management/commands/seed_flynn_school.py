"""Idempotently prepare Flynn J. Secondary School with clearly marked demo data.

This command intentionally excludes platform billing, authentication credentials,
audit history, and platform operations. It never deletes existing records.
"""
from __future__ import annotations

import re
import hashlib
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.core.files.base import ContentFile
from django.db import DatabaseError, IntegrityError, connection, transaction
from django.db.models import ForeignKey, Q
from django.utils import timezone

from apps.staff.models import Staff
from apps.students.models import Parent, Student
from apps.tenants.models import Campus, Tenant


SCHOOL_NAME = "Flynn J. Secondary School"
ADMIN_EMAIL = "neltra.tech@gmail.com"
OPERATIONAL_APPS = {
    "academics", "students", "admissions", "staff", "attendance",
    "examinations", "finance", "library", "hostel", "transport",
    "inventory", "hr", "payroll", "communication", "analytics",
}
EXCLUDED_MODELS = {
    # External payment callbacks and communication delivery logs are not demo data.
    "finance.PaymentWebhookEvent", "finance.PaymentIntent",
    "communication.EmailMessage", "communication.SMSMessage",
}
ONE_PER_TENANT = {
    "library.LibraryPolicy", "attendance.StaffSignInSchedule",
    "attendance.SchoolGeofence", "finance.ResultsAccessPolicy",
}


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")[:24] or "demo"


def _tenant_field(model):
    return next((field for field in model._meta.concrete_fields if field.name == "tenant"), None)


def _unique_fields(model) -> set[str]:
    result = {field.name for field in model._meta.concrete_fields if field.unique}
    for group in model._meta.unique_together:
        result.update(group)
    for constraint in model._meta.constraints:
        result.update(getattr(constraint, "fields", ()) or ())
    return result


def _choices(field):
    return [value for value, _label in field.flatchoices if value not in (None, "")]


def _scalar_value(field, model, index: int):
    name = field.name.lower()
    choices = _choices(field) if field.choices else []
    if choices:
        preference = ["draft", "pending", "other", "male", "student"] if name == "status" else ["other", "male", "student"]
        return next((value for value in preference if value in choices), choices[0])
    if field.get_internal_type() in {"EmailField"}:
        return f"demo-{_slug(model._meta.label)}-{index:03d}@example.invalid"[: field.max_length or 254]
    if field.get_internal_type() in {"SlugField"}:
        return f"demo-{_slug(model._meta.label)}-{index:03d}"[: field.max_length]
    if field.get_internal_type() in {"CharField", "TextField"}:
        if name == "first_name":
            value = "DEMO LEARNER" if model._meta.label == "students.Student" else "DEMO PERSON"
        elif name == "last_name":
            value = f"SAMPLE {index:03d}"
        elif "phone" in name:
            value = f"+256700{index:06d}"
        elif name in {"code", "employee_id", "admission_number", "sku", "ticket_number", "registration_number"}:
            value = f"DEMO-{index:04d}-{_slug(model._meta.label).upper()}"
        elif name in {"title", "name", "subject", "item_name"}:
            value = f"DEMO {_slug(model._meta.label).replace('-', ' ').title()} {index:03d}"
        elif name in {"description", "reason", "notes", "comments", "message", "body", "content", "action_taken", "strengths", "goals", "areas_for_improvement"}:
            value = "DEMO SEED ONLY — synthetic training record; not a real school transaction or personal history."
        else:
            value = f"DEMO-{index:04d}-{_slug(name)}"
        return value[: field.max_length] if field.max_length else value
    if field.get_internal_type() in {"DateField"}:
        if "birth" in name:
            return date(2010, 1, (index % 27) + 1)
        if "end" in name or "due" in name or "expiry" in name or "closing" in name:
            return date(2026, 12, 31)
        if "start" in name or "join" in name or "open" in name or "effective" in name:
            return date(2026, 1, 1)
        return date(2026, 1, 1) + timedelta(days=index)
    if field.get_internal_type() == "DateTimeField":
        base = timezone.make_aware(datetime(2026, 1, 1, 9, 0))
        return base + timedelta(days=index)
    if field.get_internal_type() == "TimeField":
        return time((9 if "end" in name or "arrival" in name else 8) + (index % 7), 0)
    if field.get_internal_type() == "DecimalField":
        if name in {"overall_rating", "rating"}:
            return Decimal("3.0")
        whole_digits = max(1, field.max_digits - field.decimal_places)
        maximum = (Decimal(10) ** whole_digits) - (Decimal(10) ** -field.decimal_places)
        return min(Decimal("100.00"), maximum)
    if field.get_internal_type() in {"FloatField"}:
        return 0.0
    if field.get_internal_type() in {"PositiveIntegerField", "PositiveSmallIntegerField", "PositiveBigIntegerField"}:
        if name == "year":
            return 2017 + index
        return index + 1
    if field.get_internal_type() in {"IntegerField", "SmallIntegerField", "BigIntegerField"}:
        if name == "year":
            return 2017 + index
        return index + 1
    if field.get_internal_type() == "BooleanField":
        return False
    if field.get_internal_type() == "JSONField":
        return {}
    return None


def _related_queryset(field, tenant):
    related = field.related_model
    manager = related._base_manager
    if _tenant_field(related):
        return manager.filter(tenant_id=tenant.pk, is_deleted=False) if any(
            item.name == "is_deleted" for item in related._meta.concrete_fields
        ) else manager.filter(tenant_id=tenant.pk)
    return manager.all()


def _demo_students(tenant):
    from apps.students.models import Student
    return list(Student.objects.filter(tenant=tenant, first_name__startswith="DEMO LEARNER").order_by("pk"))


def _make_instance(model, tenant, admin, index: int):
    values = {}
    unique = _unique_fields(model)
    for offset, field in enumerate(model._meta.concrete_fields):
        if field.primary_key or field.name in {"created_at", "updated_at", "is_deleted"}:
            continue
        if field.name == "tenant":
            values[field.name] = tenant
            continue
        if field.name in {"created_by", "updated_by"}:
            values[field.name] = admin
            continue
        if field.is_relation and isinstance(field, ForeignKey):
            if field.null or field.blank:
                continue
            queryset = _related_queryset(field, tenant)
            if field.one_to_one:
                used = model._base_manager.filter(tenant_id=tenant.pk).values_list(field.attname, flat=True)
                queryset = queryset.exclude(pk__in=used)
            if field.related_model._meta.label == "students.Student" and model._meta.app_label in OPERATIONAL_APPS:
                queryset = queryset.filter(first_name__startswith="DEMO LEARNER")
            if field.related_model._meta.label == "staff.Staff" and (
                model._meta.app_label in {"hr", "payroll", "transport"}
                or model._meta.label in {"staff.Teacher", "academics.TeachingAssignment"}
            ):
                queryset = queryset.filter(
                    Q(employee_id__startswith=f"{tenant.code}-EMP")
                    | Q(employee_id__startswith="DEMO-")
                )
            candidates = list(queryset.order_by("pk")[:200])
            if not candidates:
                return None
            values[field.name] = candidates[(index + offset * 3) % len(candidates)]
            continue
        if field.get_internal_type() == "FileField":
            if model._meta.label == "admissions.ApplicationDocument":
                continue
            if not field.null and not field.blank:
                return None
        if field.name in {"notes", "description", "reason", "comments"} and field.get_internal_type() == "TextField":
            values[field.name] = "DEMO SEED ONLY — synthetic training record; not a real school transaction or personal history."
            continue
        if field.has_default() and field.name not in unique and field.name not in {"status", "approval_status", "is_paid", "is_posted"}:
            continue
        if field.blank and field.name not in unique:
            continue
        value = _scalar_value(field, model, index)
        if value is not None:
            values[field.name] = value
        elif not field.null:
            return None
    if model._meta.label == "library.BorrowRecord":
        student = model._meta.get_field("student").related_model.objects.filter(tenant=tenant).order_by("pk").first()
        if student:
            values.update(student=student, staff=None, borrower_type="student")
    if model._meta.label == "library.BookReservation":
        student = model._meta.get_field("student").related_model.objects.filter(tenant=tenant).order_by("pk").first()
        if student:
            values.update(student=student, staff=None, borrower_type="student")
    if model._meta.label == "library.LibraryFine":
        students = _demo_students(tenant)
        if students:
            values.update(student=students[index % len(students)], staff=None)
    if model._meta.label in {"library.BorrowRecord", "library.BookReservation"}:
        students = _demo_students(tenant)
        if students:
            values.update(student=students[index % len(students)], staff=None, borrower_type="student")
    if model._meta.label == "attendance.AttendanceRecord":
        students = _demo_students(tenant)
        if students:
            values.update(student=students[index % len(students)], staff=None, attendee_type="student", remarks="DEMO SEED ONLY — sample attendance, not an actual attendance event.")
    if model._meta.label == "hr.Leave":
        leave_day = date(2026, 1, 1) + timedelta(days=index)
        values.update(start_date=leave_day, end_date=leave_day, days=1)
    if model._meta.label == "library.LibraryAcquisitionLine":
        values["quantity"] = 1
    if model._meta.label == "finance.FeePayment":
        values.update(
            status="pending", approval_status="pending", received_by=None,
            approved_by=None, approved_at=None,
            notes="DEMO SEED ONLY — synthetic pending payment example; no money was received or processed.",
        )
    if model._meta.label == "finance.Refund":
        values["status"] = "pending"
    if model._meta.label == "finance.JournalEntry":
        values["is_posted"] = False
    if model._meta.label == "finance.StudentFeeBalance":
        values.update(total_billed=Decimal("0"), total_paid=Decimal("0"), balance=Decimal("0"), status="cleared")
    if model._meta.label == "admissions.AdmissionApplication":
        values.update(
            first_name="DEMO APPLICANT", last_name=f"SAMPLE {index:03d}",
            parent_name="DEMO GUARDIAN", email=f"applicant-{index:03d}@example.invalid",
            parent_email=f"guardian-{index:03d}@example.invalid",
            notes="DEMO SEED ONLY — synthetic application for product demonstration.",
            status="draft",
        )
    instance = model(**values)
    if model._meta.label == "admissions.ApplicationDocument":
        payload = (
            "DEMO SEED ONLY\n"
            "Synthetic attachment for product demonstration.\n"
            "This file contains no real applicant data and is not an official school document.\n"
        ).encode("utf-8")
        instance.original_name = f"DEMO-SYNTHETIC-ATTACHMENT-{index:03d}.txt"
        instance.content_type = "text/plain"
        instance.file_size = len(payload)
        instance.sha256 = hashlib.sha256(payload).hexdigest()
        instance.file.save(instance.original_name, ContentFile(payload), save=False)
        instance._seed_file_for_cleanup = (instance.file.storage, instance.file.name)
    return instance


class Command(BaseCommand):
    help = "Seed the Flynn J. Secondary School tenant with public profile facts and marked demo records."

    def add_arguments(self, parser):
        parser.add_argument("--target", type=int, default=10, help="Minimum records per eligible school-owned table (default: 10).")
        parser.add_argument("--dry-run", action="store_true", help="Roll back generated records and only report what would be seeded.")
        parser.add_argument("--apply", action="store_true", help="Persist the additive seed. Required unless --dry-run is used.")

    def handle(self, *args, **options):
        if options["apply"] == options["dry_run"]:
            raise CommandError("Choose exactly one of --apply or --dry-run.")
        if options["target"] < 1:
            raise CommandError("--target must be a positive integer.")
        if connection.vendor != "postgresql" or connection.settings_dict.get("HOST") not in {"localhost", "127.0.0.1", "::1", ""}:
            raise CommandError("This seed command is restricted to a local PostgreSQL database.")

        tenant = Tenant.objects.filter(name=SCHOOL_NAME).first()
        if tenant is None:
            raise CommandError(f"Expected existing tenant {SCHOOL_NAME!r}; refusing to create a duplicate school implicitly.")
        User = get_user_model()
        account = User.objects.filter(email__iexact="neltra.tech@gmail.com").first()
        if account and account.tenant_id != tenant.id:
            raise CommandError("The requested administrator email already belongs to another tenant; no data was changed.")

        password = None
        if options["apply"] and account is None:
            from getpass import getpass
            password = getpass("Set the requested school administrator password (input hidden): ")
            if not password:
                raise CommandError("A non-empty administrator password is required.")

        summary = {"created": {}, "below_target": {}, "skipped": {}}
        dry_run_files = []
        with transaction.atomic():
            # Publicly listed school information; the admissions directory remains private
            # until the school confirms that it wants a public listing.
            tenant.website = "https://afss.ac.ug/"
            tenant.email = "info@afss.ac.ug"
            tenant.phone = "+256 392 849 237"
            tenant.address = "Pader Town Council, Pader District, Northern Uganda"
            tenant.city = "Pader"
            tenant.country = "Uganda"
            tenant.timezone = "Africa/Kampala"
            tenant.registration_number = "PSS/A/209"
            tenant.tagline = "Sapientia et Servitium"
            tenant.admissions_directory_enabled = False
            tenant.save(update_fields=[
                "website", "email", "phone", "address", "city", "country", "timezone",
                "registration_number", "tagline", "admissions_directory_enabled", "updated_at",
            ])
            # Do not let Django's real-payment default misrepresent synthetic seed rows.
            apps.get_model("finance", "FeePayment")._base_manager.filter(
                tenant=tenant, notes__contains="DEMO SEED ONLY",
            ).update(
                status="pending", approval_status="pending", received_by=None,
                approved_by=None, approved_at=None,
            )
            apps.get_model("finance", "JournalEntry")._base_manager.filter(
                tenant=tenant, narration__startswith="DEMO-",
            ).update(is_posted=False)
            apps.get_model("finance", "StudentFeeBalance")._base_manager.filter(
                tenant=tenant, total_billed=0, total_paid=0, balance=0,
            ).update(status="cleared")
            campus, campus_created = Campus.objects.get_or_create(
                tenant=tenant, code="PADER", defaults={
                    "name": "Pader Main Campus",
                    "address": tenant.address,
                    "city": "Pader",
                    "phone": tenant.phone,
                    "email": tenant.email,
                    "is_main": True,
                    "notes": "Seeded from the school's public profile; verify with school administration before public use.",
                },
            )
            summary["created"]["tenants.Campus"] = int(campus_created)

            # Give every demo-only learner an unmistakable synthetic identity.
            # These rows are used by admissions, academics, attendance and finance samples.
            for index in range(1, 11):
                _, created = Student.objects.get_or_create(
                    tenant=tenant, admission_number=f"DEMO-ARCFLY-{index:04d}",
                    defaults={
                        "first_name": f"DEMO LEARNER {index:02d}",
                        "last_name": "SAMPLE", "date_of_birth": date(2010, 1, (index % 27) + 1),
                        "gender": "female" if index % 2 else "male",
                        "enrollment_date": date(2026, 1, 1), "status": "active",
                        "notes": "SYNTHETIC DEMO RECORD — not a real learner; use only for product demonstration.",
                    },
                )
                summary["created"]["students.SyntheticDemo"] = summary["created"].get("students.SyntheticDemo", 0) + int(created)

            # Retain the existing staff rows, correct the one publicly confirmed
            # profile, and clearly label prior non-public placeholders.
            existing_staff = list(Staff.objects.filter(tenant=tenant).order_by("employee_id"))
            for record in existing_staff:
                if record.employee_id == "INFO":
                    record.first_name = "Atim"
                    record.middle_name = "Berna"
                    record.last_name = "Prisca"
                    record.designation = "Head Teacher (publicly listed)"
                    record.email = tenant.email
                    record.phone = tenant.phone
                    record.notes = "Name and role appear on the public school team page. Employment dates and personal contact details were not publicly verified."
                    record.save(update_fields=["first_name", "middle_name", "last_name", "designation", "email", "phone", "notes", "updated_at"])
                elif record.employee_id.startswith(f"{tenant.code}-EMP") and not record.notes:
                    record.notes = "PRE-EXISTING SEED PLACEHOLDER — identity and employment details are unverified; replace before operational use."
                    record.save(update_fields=["notes", "updated_at"])

            public_team = [
                ("Charles", "", "Okello", "Deputy Administrator"),
                ("Philliph", "", "Okidi", "Deputy Academics"),
                ("Rashal", "Obalim", "Odokopira", "Director of Studies"),
                ("Ayoko", "Nelson", "Mandela", "Publicly listed team member; role to be confirmed"),
                ("Christopher", "", "Ongom", "Bursar"),
            ]
            for index, (first, middle, last, designation) in enumerate(public_team, start=1):
                _, created = Staff.objects.get_or_create(
                    tenant=tenant, employee_id=f"AFSS-PUBLIC-{index:03d}",
                    defaults={
                        "first_name": first, "middle_name": middle, "last_name": last,
                        "email": tenant.email, "phone": tenant.phone,
                        "designation": designation, "date_joined": date(2026, 12, 18),
                        "status": "active", "has_portal_access": False,
                        "notes": "PUBLIC TEAM LISTING: name/role drawn from the school website. date_joined is a technical seed placeholder, not a verified employment date. Confirm staff status and HR details with the school before operational use.",
                        "created_by": account if account and account.pk else None,
                        "updated_by": account if account and account.pk else None,
                    },
                )
                summary["created"]["staff.PubliclyListedTeam"] = summary["created"].get("staff.PubliclyListedTeam", 0) + int(created)

            # Extra clearly synthetic staff provide safe, non-real subjects for
            # transport, attendance, HR and payroll demo workflows.
            for index in range(1, 7):
                _, created = Staff.objects.get_or_create(
                    tenant=tenant, employee_id=f"DEMO-ARCFLY-{index:03d}",
                    defaults={
                        "first_name": f"DEMO STAFF {index:02d}", "last_name": "SAMPLE",
                        "email": f"demo-staff-{index:02d}@example.invalid",
                        "phone": f"+256700000{index:03d}", "designation": "Synthetic demonstration employee",
                        "date_joined": date(2026, 1, 1), "status": "active",
                        "has_portal_access": False,
                        "notes": "SYNTHETIC DEMO RECORD — not a real employee; use only for product demonstration.",
                        "created_by": account if account and account.pk else None,
                        "updated_by": account if account and account.pk else None,
                    },
                )
                summary["created"]["staff.SyntheticDemo"] = summary["created"].get("staff.SyntheticDemo", 0) + int(created)

            if account is None:
                if options["dry_run"]:
                    account = User(email="neltra.tech@gmail.com", first_name="Flynn J.", last_name="School Administrator", role="school_admin", tenant=tenant, is_active=True, is_email_verified=True)
                    account.set_unusable_password()
                    account.save()
                else:
                    account = User.objects.create_user(
                        email="neltra.tech@gmail.com", password=password,
                        first_name="Flynn J.", last_name="School Administrator",
                        role="school_admin", tenant=tenant, is_active=True,
                        is_email_verified=True,
                    )
                summary["created"]["accounts.User"] = 1
            else:
                summary["created"]["accounts.User"] = 0

            physical_tables = set(connection.introspection.table_names())
            models = [
                model for model in apps.get_models()
                if model._meta.app_label in OPERATIONAL_APPS
                and _tenant_field(model) is not None
                and model._meta.db_table in physical_tables
                and model._meta.label not in EXCLUDED_MODELS
                and model._meta.label != "tenants.Campus"
            ]
            # Iterate to resolve dependencies such as copies -> books and payslips -> runs.
            for _pass in range(8):
                changed = False
                for model in models:
                    label = model._meta.label
                    if label in ONE_PER_TENANT:
                        target = 1
                    else:
                        target = options["target"]
                    count = model._base_manager.filter(tenant_id=tenant.id).count()
                    if count >= target:
                        continue
                    if label != "admissions.ApplicationDocument" and any(
                        field.get_internal_type() == "FileField" and not field.null and not field.blank and not field.has_default()
                        for field in model._meta.concrete_fields
                    ):
                        summary["skipped"][label] = "required file payload; no invented document file was attached"
                        continue
                    start_count = count
                    for index in range(count, target):
                        instance = _make_instance(model, tenant, account, index + 1)
                        if instance is None:
                            summary["skipped"][label] = "required tenant-scoped related records are not available"
                            break
                        if options["dry_run"] and hasattr(instance, "_seed_file_for_cleanup"):
                            dry_run_files.append(instance._seed_file_for_cleanup)
                        try:
                            with transaction.atomic():
                                instance.save(force_insert=True)
                        except (DatabaseError, ValueError, TypeError) as exc:
                            summary["skipped"][label] = f"schema/business constraint: {type(exc).__name__}"
                            break
                    new_count = model._base_manager.filter(tenant_id=tenant.id).count()
                    if new_count > start_count:
                        changed = True
                        summary["created"][label] = summary["created"].get(label, 0) + new_count - start_count
                if not changed:
                    break

            for model in models:
                target = 1 if model._meta.label in ONE_PER_TENANT else options["target"]
                actual = model._base_manager.filter(tenant_id=tenant.id).count()
                if actual < target:
                    summary["below_target"][model._meta.label] = {"actual": actual, "target": target}
                else:
                    summary["skipped"].pop(model._meta.label, None)
            # Associate only demo guardians with demo learners; no existing family links are rewritten.
            demo_students = list(Student.objects.filter(tenant=tenant, first_name__startswith="DEMO LEARNER").order_by("pk"))
            demo_parents = list(Parent.objects.filter(tenant=tenant, email__endswith="@example.invalid").order_by("pk"))
            if demo_parents:
                for index, student in enumerate(demo_students):
                    student.parents.add(demo_parents[index % len(demo_parents)])
            if options["dry_run"]:
                transaction.set_rollback(True)

        for storage, file_name in dry_run_files:
            storage.delete(file_name)

        self.stdout.write(self.style.WARNING("Dry run rolled back; no data persisted.") if options["dry_run"] else self.style.SUCCESS("Seed committed."))
        self.stdout.write(f"Tenant: {tenant.name} ({tenant.code})")
        self.stdout.write(f"Created records: {summary['created']}")
        if summary["below_target"]:
            self.stdout.write(self.style.WARNING(f"Tables below target: {summary['below_target']}"))
        if summary["skipped"]:
            self.stdout.write(self.style.WARNING(f"Skipped details: {summary['skipped']}"))
