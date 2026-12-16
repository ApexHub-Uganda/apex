from __future__ import annotations

from django.db import models
from rest_framework import serializers

from apps.admissions.models import (
    AdmissionApplication, AdmissionFormVersion, AdmissionIntake, AdmissionVacancy, ApplicationDocument,
)
from apps.core.email_validation import validate_deliverable_email
from apps.admissions.services import validate_form_definition
from apps.tenants.models import Campus

READ_ONLY = ["id", "tenant", "created_at", "updated_at", "created_by", "updated_by", "is_deleted"]


class AdmissionVacancySerializer(serializers.ModelSerializer):
    school_class_name = serializers.CharField(source="school_class.name", read_only=True)
    academic_year_name = serializers.CharField(source="academic_year.name", read_only=True)
    remaining_openings = serializers.IntegerField(read_only=True)
    is_open = serializers.BooleanField(read_only=True)
    campuses = serializers.PrimaryKeyRelatedField(many=True, queryset=Campus.objects.all(), required=False)
    campus_names = serializers.SerializerMethodField()

    class Meta:
        model = AdmissionVacancy
        fields = [
            "id",
            "title",
            "description",
            "grade_levels",
            "school_class",
            "school_class_name",
            "academic_year",
            "academic_year_name",
            "admission_intake",
            "campuses",
            "campus_names",
            "openings_count",
            "filled_count",
            "reserved_count",
            "remaining_openings",
            "application_deadline",
            "contact_email",
            "contact_phone",
            "is_active",
            "is_published",
            "show_on_landing",
            "show_on_parent_portal",
            "is_open",
            "created_at",
            "updated_at",
        ]
        read_only_fields = READ_ONLY + ["filled_count", "reserved_count", "remaining_openings", "is_open", "campus_names"]

    def get_campus_names(self, obj):
        return list(obj.campuses.filter(is_active=True).values_list("name", flat=True))

    def validate(self, attrs):
        email = attrs.get("contact_email", getattr(self.instance, "contact_email", ""))
        if email:
            error = validate_deliverable_email(email, required=False)
            if error:
                raise serializers.ValidationError({"contact_email": error})
        openings = attrs.get("openings_count", getattr(self.instance, "openings_count", 1))
        filled = getattr(self.instance, "filled_count", 0) if self.instance else 0
        reserved = getattr(self.instance, "reserved_count", 0) if self.instance else 0
        if openings < filled + reserved:
            raise serializers.ValidationError(
                {"openings_count": f"Cannot be less than filled and reserved places ({filled + reserved})."},
            )
        tenant = self._tenant()
        if tenant:
            school_class = attrs.get("school_class", getattr(self.instance, "school_class", None))
            year = attrs.get("academic_year", getattr(self.instance, "academic_year", None))
            intake = attrs.get("admission_intake", getattr(self.instance, "admission_intake", None))
            if school_class and school_class.tenant_id != tenant.id:
                raise serializers.ValidationError({"school_class": "Select a class belonging to this school."})
            if year and year.tenant_id != tenant.id:
                raise serializers.ValidationError({"academic_year": "Select an academic year belonging to this school."})
            if intake and intake.tenant_id != tenant.id:
                raise serializers.ValidationError({"admission_intake": "Select an intake belonging to this school."})
            campuses = attrs.get("campuses")
            if campuses is not None and any(c.tenant_id != tenant.id or not c.is_active for c in campuses):
                raise serializers.ValidationError({"campuses": "Select only active campuses belonging to this school."})
        return attrs

    def _tenant(self):
        request = self.context.get("request")
        if not request:
            return None
        from apps.tenants.context import TenantContext
        return TenantContext.get_tenant() or getattr(request.user, "tenant", None)


class PublicAdmissionVacancySerializer(serializers.ModelSerializer):
    school_name = serializers.CharField(source="tenant.name", read_only=True)
    school_code = serializers.CharField(source="tenant.code", read_only=True)
    school_class_name = serializers.CharField(source="school_class.name", read_only=True)
    remaining_openings = serializers.IntegerField(read_only=True)
    is_open = serializers.BooleanField(read_only=True)
    campuses = serializers.SerializerMethodField()
    intake_name = serializers.CharField(source="admission_intake.name", read_only=True)
    form_version = serializers.SerializerMethodField()
    school_city = serializers.CharField(source="tenant.city", read_only=True)
    school_country = serializers.CharField(source="tenant.country", read_only=True)

    class Meta:
        model = AdmissionVacancy
        fields = [
            "id",
            "title",
            "description",
            "grade_levels",
            "school_name",
            "school_code",
            "school_class_name",
            "school_city",
            "school_country",
            "intake_name",
            "campuses",
            "form_version",
            "openings_count",
            "filled_count",
            "remaining_openings",
            "application_deadline",
            "contact_email",
            "contact_phone",
            "is_open",
        ]

    def get_campuses(self, obj):
        selected = obj.campuses.filter(is_active=True)
        if not selected.exists() and obj.admission_intake_id:
            selected = obj.admission_intake.campuses.filter(is_active=True)
        if not selected.exists():
            selected = obj.tenant.campuses.filter(is_active=True)
        return [{"id": str(c.id), "name": c.name, "city": c.city, "address": c.address} for c in selected]

    def get_form_version(self, obj):
        form = obj.form_versions.filter(published_at__isnull=False, retired_at__isnull=True).order_by("-version").first()
        if not form:
            return None
        return {
            "id": str(form.id), "version": form.version, "fields": form.fields,
            "required_documents": form.required_documents, "eligibility_rules": form.eligibility_rules,
        }


class AdmissionApplicationSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    student_name = serializers.SerializerMethodField()
    student_admission_number = serializers.CharField(
        source="student.admission_number",
        read_only=True,
    )
    vacancy_title = serializers.CharField(source="vacancy.title", read_only=True)
    admitted_class_name = serializers.CharField(source="admitted_class.name", read_only=True)
    campus_name = serializers.CharField(source="campus.name", read_only=True)
    uploaded_documents = serializers.SerializerMethodField()
    events = serializers.SerializerMethodField()

    class Meta:
        model = AdmissionApplication
        fields = [
            "id",
            "first_name",
            "middle_name",
            "last_name",
            "full_name",
            "date_of_birth",
            "gender",
            "email",
            "phone",
            "address",
            "parent_name",
            "parent_email",
            "parent_phone",
            "parent_relationship",
            "vacancy",
            "vacancy_title",
            "admission_intake",
            "campus",
            "campus_name",
            "answers",
            "submitted_at",
            "grade_applied",
            "previous_school",
            "application_date",
            "status",
            "duplicate_flag",
            "notes",
            "documents",
            "uploaded_documents",
            "events",
            "student",
            "student_name",
            "student_admission_number",
            "admission_date",
            "admitted_class",
            "admitted_class_name",
            "created_at",
            "updated_at",
        ]
        read_only_fields = READ_ONLY + [
            "student",
            "admission_date",
            "student_name",
            "student_admission_number",
            "full_name",
            "duplicate_flag",
            "applicant",
            "form_version",
            "submitted_at",
        ]

    def get_student_name(self, obj: AdmissionApplication) -> str:
        if obj.student_id:
            return obj.student.full_name
        return ""

    def get_uploaded_documents(self, obj):
        return [{
            "id": str(document.id), "category": document.category,
            "original_name": document.original_name, "content_type": document.content_type,
            "file_size": document.file_size, "status": document.status,
            "reviewer_note": document.reviewer_note,
        } for document in sorted((item for item in obj.uploaded_documents.all() if not item.is_deleted),
                                 key=lambda item: (item.created_at, str(item.id)))]

    def get_events(self, obj):
        return [{
            "action": event.action, "from_status": event.from_status, "to_status": event.to_status,
            "visibility": event.visibility, "message": event.message, "created_at": event.created_at,
        } for event in sorted(obj.events.all(), key=lambda item: (item.created_at, str(item.id)))]

    def validate(self, attrs):
        for field in ("email", "parent_email"):
            if field in attrs or not self.partial:
                email = attrs.get(field, getattr(self.instance, field, ""))
                if email:
                    error = validate_deliverable_email(email, required=False)
                    if error:
                        raise serializers.ValidationError({field: error})

        status = attrs.get("status", getattr(self.instance, "status", "pending"))
        if status == "admitted" and (not self.instance or self.instance.status != "admitted"):
            raise serializers.ValidationError({"status": "Use the admission action to create the learner record."})
        if self.instance and self.instance.status == "admitted" and status != "admitted":
            raise serializers.ValidationError({"status": "Admitted applications cannot change status here."})
        return attrs


class AdmissionIntakeSerializer(serializers.ModelSerializer):
    campuses = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Campus.objects.all(), required=False,
    )

    class Meta:
        model = AdmissionIntake
        fields = ["id", "name", "academic_year", "opens_at", "closes_at", "status", "campuses", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs):
        request = self.context.get("request")
        tenant = getattr(request.user, "tenant", None) if request else None
        if tenant:
            year = attrs.get("academic_year", getattr(self.instance, "academic_year", None))
            if year and year.tenant_id != tenant.id:
                raise serializers.ValidationError({"academic_year": "Select an academic year belonging to this school."})
            campuses = attrs.get("campuses")
            if campuses is not None and any(c.tenant_id != tenant.id or not c.is_active for c in campuses):
                raise serializers.ValidationError({"campuses": "Select only active campuses belonging to this school."})
        opens = attrs.get("opens_at", getattr(self.instance, "opens_at", None))
        closes = attrs.get("closes_at", getattr(self.instance, "closes_at", None))
        if opens and closes and closes <= opens:
            raise serializers.ValidationError({"closes_at": "Closing time must be after opening time."})
        return attrs


class AdmissionFormVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdmissionFormVersion
        fields = ["id", "vacancy", "version", "fields", "required_documents", "eligibility_rules", "published_at", "retired_at", "created_at"]
        read_only_fields = READ_ONLY + ["version", "published_at", "retired_at", "created_at"]

    def validate(self, attrs):
        vacancy = attrs.get("vacancy", getattr(self.instance, "vacancy", None))
        request = self.context.get("request")
        tenant = getattr(request.user, "tenant", None) if request else None
        if vacancy and tenant and vacancy.tenant_id != tenant.id:
            raise serializers.ValidationError({"vacancy": "Select a vacancy belonging to this school."})
        if self.instance and self.instance.published_at:
            raise serializers.ValidationError("Published form versions are immutable. Create a new version.")
        try:
            validated = validate_form_definition(
                attrs.get("fields", getattr(self.instance, "fields", [])),
                attrs.get("required_documents", getattr(self.instance, "required_documents", [])),
                attrs.get("eligibility_rules", getattr(self.instance, "eligibility_rules", {})),
            )
        except ValueError as exc:
            raise serializers.ValidationError({"form": str(exc)}) from None
        attrs.update(validated)
        return attrs

    def create(self, validated_data):
        request = self.context.get("request")
        vacancy = validated_data["vacancy"]
        version = (AdmissionFormVersion.all_objects.filter(tenant=vacancy.tenant, vacancy=vacancy).aggregate(
            highest=models.Max("version"),
        )["highest"] or 0) + 1
        validated_data["version"] = version
        validated_data["tenant"] = vacancy.tenant
        if request:
            validated_data["created_by"] = request.user
            validated_data["updated_by"] = request.user
        return super().create(validated_data)


class ApplicantApplicationSerializer(serializers.ModelSerializer):
    school_name = serializers.CharField(source="tenant.name", read_only=True)
    vacancy_title = serializers.CharField(source="vacancy.title", read_only=True)
    campus_name = serializers.CharField(source="campus.name", read_only=True)
    events = serializers.SerializerMethodField()
    documents = serializers.SerializerMethodField()
    form_fields = serializers.SerializerMethodField()
    required_documents = serializers.SerializerMethodField()
    eligible_grade_levels = serializers.SerializerMethodField()

    class Meta:
        model = AdmissionApplication
        fields = [
            "id", "school_name", "vacancy_title", "campus_name", "first_name", "middle_name", "last_name",
            "date_of_birth", "gender", "email", "phone", "address", "parent_name", "parent_email",
            "parent_phone", "parent_relationship", "grade_applied", "previous_school", "answers", "status",
            "submitted_at", "application_date", "created_at", "updated_at", "events", "documents",
            "form_fields", "required_documents",
            "eligible_grade_levels",
        ]
        read_only_fields = fields

    def get_events(self, obj):
        events = (event for event in obj.events.all() if event.visibility == "applicant")
        return [{"action": e.action, "status": e.to_status, "message": e.message, "created_at": e.created_at}
                for e in sorted(events, key=lambda event: (event.created_at, str(event.id)))]

    def get_documents(self, obj):
        return [{"id": str(d.id), "category": d.category, "name": d.original_name, "status": d.status,
                 "created_at": d.created_at}
                for d in sorted((item for item in obj.uploaded_documents.all() if not item.is_deleted),
                                key=lambda item: (item.created_at, str(item.id)))]

    def get_form_fields(self, obj):
        return obj.form_version.fields if obj.form_version_id else []

    def get_required_documents(self, obj):
        return obj.form_version.required_documents if obj.form_version_id else []

    def get_eligible_grade_levels(self, obj):
        if obj.vacancy_id and obj.vacancy.grade_levels.strip():
            return [item.strip() for item in obj.vacancy.grade_levels.split(",") if item.strip()]
        if obj.vacancy_id and obj.vacancy.school_class_id:
            return [obj.vacancy.school_class.name]
        return []


class ApplicantDraftInputSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    middle_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    date_of_birth = serializers.DateField(required=False, allow_null=True)
    gender = serializers.ChoiceField(choices=["male", "female", "other"], required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True)
    parent_name = serializers.CharField(max_length=200, required=False, allow_blank=True)
    parent_phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    parent_relationship = serializers.ChoiceField(
        choices=["father", "mother", "guardian", "sponsor", "other"], required=False,
    )
    grade_applied = serializers.CharField(max_length=50, required=False, allow_blank=True)
    previous_school = serializers.CharField(max_length=255, required=False, allow_blank=True)
    answers = serializers.JSONField(required=False)

    def validate_answers(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("Answers must be an object.")
        return value


class AdmitApplicationSerializer(serializers.Serializer):
    school_class = serializers.UUIDField(required=False, allow_null=True)
    admission_number = serializers.CharField(required=False, allow_blank=True, max_length=50)
