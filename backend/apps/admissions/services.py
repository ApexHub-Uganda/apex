"""Admission workflow helpers."""
from __future__ import annotations

from typing import Any, Optional
import re
from datetime import date

from django.db import transaction
from django.utils import timezone

from apps.admissions.models import AdmissionApplication, AdmissionVacancy
from apps.students.models import Parent, Student

FORM_FIELD_TYPES = {"text", "email", "phone", "number", "date", "textarea", "select", "checkbox"}
RESERVED_FORM_KEYS = {
    "first_name", "middle_name", "last_name", "date_of_birth", "gender", "email", "phone",
    "address", "parent_name", "parent_email", "parent_phone", "parent_relationship",
    "grade_applied", "previous_school",
}


def validate_form_definition(fields, required_documents, eligibility_rules) -> dict[str, Any]:
    if not isinstance(fields, list) or len(fields) > 30:
        raise ValueError("Add no more than 30 custom questions.")
    cleaned_fields = []
    keys = set()
    for item in fields:
        if not isinstance(item, dict):
            raise ValueError("Each question must be an object.")
        key = str(item.get("key", "")).strip().lower()
        label = str(item.get("label", "")).strip()
        field_type = str(item.get("type", "text")).strip().lower()
        if not re.fullmatch(r"[a-z][a-z0-9_]{1,39}", key) or key in RESERVED_FORM_KEYS:
            raise ValueError("Question keys must be unique, simple names and cannot replace standard application fields.")
        if key in keys:
            raise ValueError(f"Question key '{key}' is duplicated.")
        if not label or len(label) > 120:
            raise ValueError("Every question needs a label of at most 120 characters.")
        if field_type not in FORM_FIELD_TYPES:
            raise ValueError(f"Unsupported question type: {field_type}.")
        options = item.get("options", [])
        if field_type == "select":
            if not isinstance(options, list) or not 1 <= len(options) <= 30:
                raise ValueError(f"Question '{label}' needs between 1 and 30 choices.")
            options = [str(option).strip()[:120] for option in options if str(option).strip()]
            if not options:
                raise ValueError(f"Question '{label}' needs at least one non-empty choice.")
        else:
            options = []
        keys.add(key)
        cleaned_fields.append({
            "key": key,
            "label": label,
            "type": field_type,
            "required": bool(item.get("required", False)),
            "help_text": str(item.get("help_text", ""))[:300],
            "options": options,
        })

    if not isinstance(required_documents, list) or len(required_documents) > 12:
        raise ValueError("Add no more than 12 document requirements.")
    documents, doc_keys = [], set()
    for item in required_documents:
        if not isinstance(item, dict):
            raise ValueError("Each document requirement must be an object.")
        key = str(item.get("key", "")).strip().lower()
        label = str(item.get("label", "")).strip()
        if not re.fullmatch(r"[a-z][a-z0-9_]{1,39}", key) or key in doc_keys or not label:
            raise ValueError("Document categories need unique simple keys and a label.")
        doc_keys.add(key)
        documents.append({"key": key, "label": label[:120], "required": bool(item.get("required", True))})

    if not isinstance(eligibility_rules, dict):
        raise ValueError("Eligibility rules must be an object.")
    allowed = {"minimum_age", "maximum_age", "previous_school_required"}
    if set(eligibility_rules) - allowed:
        raise ValueError("Only minimum age, maximum age, and previous-school requirements are supported.")
    rules = {}
    for key in ("minimum_age", "maximum_age"):
        if key in eligibility_rules and eligibility_rules[key] not in (None, ""):
            try:
                age = int(eligibility_rules[key])
            except (TypeError, ValueError):
                raise ValueError(f"{key.replace('_', ' ').title()} must be a whole number.") from None
            if not 0 <= age <= 100:
                raise ValueError("Age requirements must be between 0 and 100.")
            rules[key] = age
    if rules.get("minimum_age", 0) > rules.get("maximum_age", 100):
        raise ValueError("Minimum age cannot be greater than maximum age.")
    rules["previous_school_required"] = bool(eligibility_rules.get("previous_school_required", False))
    return {"fields": cleaned_fields, "required_documents": documents, "eligibility_rules": rules}


def validate_application_payload(*, data, form_version, uploaded_documents, vacancy=None):
    errors = {}
    required = ("first_name", "last_name", "date_of_birth", "gender", "parent_name", "parent_phone", "grade_applied")
    for field in required:
        if not str(data.get(field, "") or "").strip():
            errors[field] = "This field is required."
    if data.get("gender") and data.get("gender") not in {"male", "female", "other"}:
        errors["gender"] = "Select a valid gender."
    if vacancy:
        eligible_grades = [item.strip() for item in vacancy.grade_levels.split(",") if item.strip()]
        if not eligible_grades and vacancy.school_class_id:
            eligible_grades = [vacancy.school_class.name]
        if eligible_grades and data.get("grade_applied") not in eligible_grades:
            errors["grade_applied"] = "Select an entry class offered for this opportunity."
    try:
        dob = date.fromisoformat(str(data.get("date_of_birth", "")))
    except (TypeError, ValueError):
        dob = None
        if data.get("date_of_birth"):
            errors["date_of_birth"] = "Enter a valid date."
    if dob and dob >= timezone.localdate():
        errors["date_of_birth"] = "Date of birth must be in the past."

    answers = data.get("answers") or {}
    if not isinstance(answers, dict):
        errors["answers"] = "Answers must be an object."
        answers = {}
    schema = form_version.fields if form_version else []
    allowed_keys = {item["key"] for item in schema}
    if set(answers) - allowed_keys:
        errors["answers"] = "Answers contain a field that is not in this form version. Refresh the form and try again."
    for field in schema:
        value = answers.get(field["key"])
        if field["required"] and (value is None or value == "" or value is False):
            errors[f"answers.{field['key']}"] = "This field is required."
            continue
        if value in (None, ""):
            continue
        kind = field["type"]
        valid = True
        if kind == "checkbox":
            valid = isinstance(value, bool)
        elif kind == "select":
            valid = str(value) in field["options"]
        elif kind == "number":
            try:
                float(value)
            except (TypeError, ValueError):
                valid = False
        elif kind == "date":
            try:
                date.fromisoformat(str(value))
            except ValueError:
                valid = False
        elif kind == "email":
            valid = "@" in str(value) and len(str(value)) <= 254
        elif kind in {"text", "textarea", "phone"}:
            valid = isinstance(value, str) and len(value) <= 4000
        if not valid:
            errors[f"answers.{field['key']}"] = "Enter a valid answer."

    rules = form_version.eligibility_rules if form_version else {}
    if dob and (rules.get("minimum_age") is not None or rules.get("maximum_age") is not None):
        today = timezone.localdate()
        age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
        if rules.get("minimum_age") is not None and age < rules["minimum_age"]:
            errors["date_of_birth"] = f"Applicant must be at least {rules['minimum_age']} years old."
        if rules.get("maximum_age") is not None and age > rules["maximum_age"]:
            errors["date_of_birth"] = f"Applicant must be no older than {rules['maximum_age']} years."
    if rules.get("previous_school_required") and not str(data.get("previous_school", "")).strip():
        errors["previous_school"] = "Previous school is required for this intake."

    uploaded_categories = set(uploaded_documents.filter(status__in=["pending", "accepted"]).values_list("category", flat=True))
    for requirement in (form_version.required_documents if form_version else []):
        if requirement.get("required") and requirement["key"] not in uploaded_categories:
            errors[f"document.{requirement['key']}"] = f"Upload {requirement['label']}."
    if errors:
        return None, errors
    return answers, {}


def _next_admission_number(tenant) -> str:
    code = (tenant.code or "SCH").upper()
    count = Student.all_objects.filter(tenant=tenant, is_deleted=False).count() + 1
    candidate = f"{code}-{count:04d}"
    while Student.all_objects.filter(tenant=tenant, admission_number=candidate).exists():
        count += 1
        candidate = f"{code}-{count:04d}"
    return candidate


@transaction.atomic
def admit_application(
    application: AdmissionApplication,
    *,
    school_class=None,
    admission_number: Optional[str] = None,
    user: Any = None,
) -> Student:
    application = AdmissionApplication.all_objects.select_for_update(of=("self",)).select_related("vacancy").get(
        pk=application.pk, is_deleted=False,
    )
    if application.status == "admitted" and application.student_id:
        return application.student

    tenant = application.tenant
    if tenant is None:
        raise ValueError("Application has no tenant.")

    from apps.tenants.models import Tenant
    Tenant.objects.select_for_update().get(pk=tenant.pk)

    if admission_number:
        if Student.all_objects.filter(tenant=tenant, admission_number=admission_number).exists():
            raise ValueError(f"Admission number '{admission_number}' already exists.")
    else:
        admission_number = _next_admission_number(tenant)

    resolved_class = school_class or application.admitted_class
    if resolved_class is None and application.vacancy and application.vacancy.school_class_id:
        resolved_class = application.vacancy.school_class

    if application.vacancy_id:
        vacancy = AdmissionVacancy.all_objects.select_for_update().get(pk=application.vacancy_id)
        # Approved portal applications already hold a reserved place. Direct legacy
        # admissions still need an unreserved opening.
        if vacancy.remaining_openings <= 0 and application.status != "approved":
            raise ValueError("This vacancy no longer has an available place.")

    today = timezone.localdate()
    student = Student.all_objects.create(
        tenant=tenant,
        admission_number=admission_number,
        first_name=application.first_name,
        middle_name=application.middle_name,
        last_name=application.last_name,
        date_of_birth=application.date_of_birth,
        gender=application.gender,
        email=application.email,
        phone=application.phone,
        address=application.address,
        previous_school=application.previous_school,
        school_class=resolved_class,
        enrollment_date=today,
        status="active",
        created_by=user,
        updated_by=user,
    )

    application.student = student
    application.status = "admitted"
    application.admission_date = today
    application.admitted_class = resolved_class
    if user:
        application.updated_by = user
    application.save(
        update_fields=[
            "student",
            "status",
            "admission_date",
            "admitted_class",
            "updated_by",
            "updated_at",
        ],
    )

    parent_names = (application.parent_name or "Guardian").strip().split(maxsplit=1)
    parent, created = Parent.objects.get_or_create(
        tenant=tenant,
        email=(application.parent_email or "").strip().lower(),
        phone=(application.parent_phone or "").strip(),
        defaults={
            "first_name": parent_names[0],
            "last_name": parent_names[-1] if len(parent_names) > 1 else "",
            "relationship_to_student": application.parent_relationship or "guardian",
            "address": application.address or "",
        },
    )
    student.parents.add(parent)

    if application.vacancy_id:
        vacancy = AdmissionVacancy.all_objects.select_for_update().get(pk=application.vacancy_id)
        vacancy.filled_count = min(vacancy.openings_count, vacancy.filled_count + 1)
        vacancy.reserved_count = max(0, vacancy.reserved_count - 1)
        if user:
            vacancy.updated_by = user
        vacancy.save(update_fields=["filled_count", "reserved_count", "updated_by", "updated_at"])

    return student


@transaction.atomic
def reject_application(application: AdmissionApplication, *, reason: str = "", user: Any = None) -> None:
    application = AdmissionApplication.all_objects.select_for_update().get(pk=application.pk)
    if application.vacancy_id and application.status == "approved":
        vacancy = AdmissionVacancy.all_objects.select_for_update().get(pk=application.vacancy_id)
        vacancy.reserved_count = max(0, vacancy.reserved_count - 1)
        vacancy.save(update_fields=["reserved_count", "updated_at"])
    application.status = "rejected"
    if reason:
        application.notes = f"{application.notes}\n\nRejection: {reason}".strip()
    if user:
        application.updated_by = user
    application.save(update_fields=["status", "notes", "updated_by", "updated_at"])
