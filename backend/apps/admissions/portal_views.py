"""Public discovery and applicant-owned admissions APIs."""
from __future__ import annotations

import hashlib
import logging
import os
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.http import FileResponse
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.admissions.applicant_auth import ApplicantTokenAuthentication, IsApplicant, request_email_code, verify_email_code
from apps.admissions.models import (
    AdmissionApplication, AdmissionFormVersion, AdmissionIntake, AdmissionVacancy,
    ApplicantAccount, ApplicationDocument, ApplicationEvent,
)
from apps.admissions.serializers import (
    ApplicantDraftInputSerializer, AdmissionFormVersionSerializer, AdmissionIntakeSerializer, ApplicantApplicationSerializer,
    PublicAdmissionVacancySerializer,
)
from apps.admissions.services import validate_application_payload
from apps.core.constants import TenantStatus
from apps.core.permissions import IsStaffMember, RequiresFeature, TenantActivePermission
from apps.core.views import BaseModelViewSet
from apps.tenants.models import Campus, Tenant

logger = logging.getLogger(__name__)


def _public_tenant(tenant: Tenant) -> bool:
    return bool(
        tenant.status == TenantStatus.ACTIVE
        and tenant.is_verified
        and not tenant.is_suspended
        and tenant.admissions_directory_enabled
        and tenant.has_feature("admission_vacancies")
    )


def _school_public_payload(tenant):
    vacancies = AdmissionVacancy.all_objects.filter(
        tenant=tenant, is_deleted=False, is_active=True, is_published=True,
        admission_intake__status="open",
    ).select_related("tenant", "school_class", "academic_year", "admission_intake").prefetch_related(
        "campuses", "admission_intake__campuses", "form_versions",
    )
    opportunities = []
    today = timezone.localdate()
    for vacancy in vacancies:
        if vacancy.application_deadline and vacancy.application_deadline < today:
            continue
        if vacancy.remaining_openings <= 0 or not vacancy.admission_intake.accepts_applications:
            continue
        form = vacancy.form_versions.filter(published_at__isnull=False, retired_at__isnull=True).order_by("-version").first()
        if not form:
            continue
        opportunities.append(PublicAdmissionVacancySerializer(vacancy).data)
    if not opportunities:
        return None
    logo_url = ""
    if tenant.logo:
        try:
            logo_url = tenant.logo.url
        except (ValueError, AttributeError):
            pass
    campuses = tenant.campuses.filter(is_active=True).order_by("-is_main", "name")
    return {
        "id": str(tenant.id), "slug": tenant.slug, "name": tenant.name, "tagline": tenant.tagline,
        "city": tenant.city, "country": tenant.country, "address": tenant.address,
        "website": tenant.website, "logo": logo_url,
        "campuses": [{"id": str(c.id), "name": c.name, "city": c.city, "address": c.address,
                      "is_main": c.is_main} for c in campuses],
        "opportunities": opportunities,
    }


class PublicSchoolDirectoryView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        search = (request.query_params.get("search") or "").strip()[:100]
        city = (request.query_params.get("city") or "").strip()[:100]
        country = (request.query_params.get("country") or "").strip()[:100]
        qs = Tenant.objects.filter(
            status=TenantStatus.ACTIVE, is_verified=True, is_suspended=False, admissions_directory_enabled=True,
        ).order_by("name")
        if search:
            from django.db.models import Q
            qs = qs.filter(Q(name__icontains=search) | Q(city__icontains=search) | Q(tagline__icontains=search))
        if city:
            qs = qs.filter(city__icontains=city)
        if country:
            qs = qs.filter(country__iexact=country)
        schools, count = [], 0
        for tenant in qs[:250]:
            if not _public_tenant(tenant):
                continue
            payload = _school_public_payload(tenant)
            if payload:
                count += 1
                if count > 100:
                    break
                schools.append(payload)
        return Response({"success": True, "data": {"schools": schools, "count": len(schools)}})


class PublicSchoolDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        tenant = Tenant.objects.filter(slug=slug).first()
        if not tenant or not _public_tenant(tenant):
            return Response({"success": False, "message": "School not found."}, status=status.HTTP_404_NOT_FOUND)
        payload = _school_public_payload(tenant)
        if not payload:
            return Response({"success": False, "message": "School not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response({"success": True, "data": {"school": payload}})


class ApplicantCodeRequestView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "applicant_code"

    def post(self, request):
        from django.core.validators import EmailValidator
        from django.core.exceptions import ValidationError

        email = ApplicantAccount.normalize_email(request.data.get("email", ""))
        try:
            EmailValidator()(email)
        except ValidationError:
            return Response({"success": False, "message": "Enter a valid email address."}, status=400)
        try:
            request_email_code(email, ip_address=request.META.get("REMOTE_ADDR", ""))
        except Exception:
            logger.exception("Applicant one-time code could not be sent")
        # Keep the response identical regardless of whether an account already exists.
        return Response({"success": True, "message": "If the address can receive mail, a sign-in code has been sent."})


class ApplicantCodeVerifyView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "applicant_code_verify"

    def post(self, request):
        email = ApplicantAccount.normalize_email(request.data.get("email", ""))
        code = str(request.data.get("code", "")).strip()
        if len(code) != 6 or not code.isdigit():
            return Response({"success": False, "message": "That code is invalid or expired."}, status=400)
        verified = verify_email_code(email, code)
        if not verified:
            return Response({"success": False, "message": "That code is invalid or expired."}, status=400)
        applicant, session, token = verified
        return Response({"success": True, "data": {
            "token": token, "expires_at": session.expires_at, "email": applicant.email,
        }})


class ApplicantLogoutView(APIView):
    authentication_classes = [ApplicantTokenAuthentication]
    permission_classes = [IsApplicant]

    def post(self, request):
        request.auth.revoked_at = timezone.now()
        request.auth.save(update_fields=["revoked_at"])
        return Response({"success": True, "message": "Signed out."})


class ApplicantMeView(APIView):
    authentication_classes = [ApplicantTokenAuthentication]
    permission_classes = [IsApplicant]

    def get(self, request):
        return Response({"success": True, "data": {"email": request.user.email}})


class ApplicantApplicationListCreateView(APIView):
    authentication_classes = [ApplicantTokenAuthentication]
    permission_classes = [IsApplicant]

    def get(self, request):
        qs = AdmissionApplication.all_objects.filter(
            applicant=request.user, is_deleted=False,
        ).select_related("tenant", "vacancy", "campus").prefetch_related("events", "uploaded_documents")
        return Response({"success": True, "data": ApplicantApplicationSerializer(qs, many=True).data})

    @transaction.atomic
    def post(self, request):
        vacancy = AdmissionVacancy.all_objects.filter(
            pk=request.data.get("vacancy"), is_deleted=False,
        ).select_for_update(of=("self",)).select_related("tenant", "admission_intake").first()
        if not vacancy or not _public_tenant(vacancy.tenant) or not vacancy.is_open:
            return Response({"success": False, "message": "This application opportunity is no longer available."}, status=404)
        form = vacancy.form_versions.filter(published_at__isnull=False, retired_at__isnull=True).order_by("-version").first()
        if not form or not vacancy.admission_intake_id:
            return Response({"success": False, "message": "This school has not opened online applications for this opportunity."}, status=409)
        if not vacancy.admission_intake.accepts_applications:
            return Response({"success": False, "message": "This admission period is not accepting applications."}, status=409)
        campuses = list(vacancy.campuses.filter(is_active=True))
        if not campuses:
            campuses = list(vacancy.admission_intake.campuses.filter(is_active=True))
        if not campuses:
            campuses = list(vacancy.tenant.campuses.filter(is_active=True))
        campus_id = request.data.get("campus")
        campus = next((c for c in campuses if str(c.id) == str(campus_id)), None) if campus_id else None
        if len(campuses) == 1 and campus is None:
            campus = campuses[0]
        if campuses and not campus:
            return Response({"success": False, "message": "Select a campus for this application."}, status=400)

        existing = AdmissionApplication.all_objects.filter(
            applicant=request.user, vacancy=vacancy, campus=campus, is_deleted=False,
            status__in=["draft", "pending", "under_review", "info_requested", "approved", "waitlisted"],
        ).first()
        if existing:
            return Response({"success": True, "data": ApplicantApplicationSerializer(existing).data}, status=200)

        # A verified guardian may only create their own application and contact channel.
        application = AdmissionApplication.all_objects.create(
            tenant=vacancy.tenant,
            vacancy=vacancy,
            admission_intake=vacancy.admission_intake,
            form_version=form,
            campus=campus,
            applicant=request.user,
            parent_email=request.user.email,
            grade_applied=vacancy.school_class.name if vacancy.school_class_id else (vacancy.grade_levels.split(",")[0].strip()),
            application_date=None,
            status="draft",
        )
        ApplicationEvent.objects.create(
            tenant=vacancy.tenant, application=application, actor_applicant=request.user,
            action="draft_created", from_status="", to_status="draft", visibility="staff",
        )
        return Response({"success": True, "data": ApplicantApplicationSerializer(application).data}, status=201)


EDITABLE_APPLICATION_FIELDS = {
    "first_name", "middle_name", "last_name", "date_of_birth", "gender", "email", "phone", "address",
    "parent_name", "parent_phone", "parent_relationship", "grade_applied", "previous_school", "answers",
}


class ApplicantApplicationDetailView(APIView):
    authentication_classes = [ApplicantTokenAuthentication]
    permission_classes = [IsApplicant]

    def _get_application(self, request, application_id):
        return AdmissionApplication.all_objects.filter(
            pk=application_id, applicant=request.user, is_deleted=False,
        ).select_related("tenant", "vacancy", "campus", "form_version", "admission_intake").first()

    def get(self, request, application_id):
        application = self._get_application(request, application_id)
        if not application:
            return Response({"success": False, "message": "Application not found."}, status=404)
        return Response({"success": True, "data": ApplicantApplicationSerializer(application).data})

    def patch(self, request, application_id):
        application = self._get_application(request, application_id)
        if not application:
            return Response({"success": False, "message": "Application not found."}, status=404)
        if application.status not in {"draft", "info_requested"}:
            return Response({"success": False, "message": "Submitted applications can only be changed when the school requests more information."}, status=409)
        unknown = set(request.data.keys()) - EDITABLE_APPLICATION_FIELDS
        if unknown:
            return Response({"success": False, "message": "One or more fields cannot be changed."}, status=400)
        draft = ApplicantDraftInputSerializer(data=request.data, partial=True)
        draft.is_valid(raise_exception=True)
        for field, value in draft.validated_data.items():
            setattr(application, field, value)
        application.parent_email = request.user.email
        application.save()
        return Response({"success": True, "data": ApplicantApplicationSerializer(application).data})


class ApplicantApplicationSubmitView(APIView):
    authentication_classes = [ApplicantTokenAuthentication]
    permission_classes = [IsApplicant]

    @transaction.atomic
    def post(self, request, application_id):
        application = AdmissionApplication.all_objects.select_for_update(of=("self",)).select_related(
            "tenant", "vacancy", "admission_intake", "form_version",
        ).filter(pk=application_id, applicant=request.user, is_deleted=False).first()
        if not application:
            return Response({"success": False, "message": "Application not found."}, status=404)
        if application.status not in {"draft", "info_requested"}:
            return Response({"success": True, "message": "This application has already been submitted.",
                             "data": ApplicantApplicationSerializer(application).data})
        vacancy = AdmissionVacancy.all_objects.select_for_update(of=("self",)).select_related("admission_intake", "tenant").get(pk=application.vacancy_id)
        tenant_can_process = bool(
            vacancy.tenant.status == TenantStatus.ACTIVE and vacancy.tenant.is_verified
            and not vacancy.tenant.is_suspended and vacancy.tenant.has_feature("admission_vacancies")
        )
        if not tenant_can_process or (application.status == "draft" and not vacancy.is_open):
            return Response({"success": False, "message": "This application period has closed."}, status=409)
        if application.status == "draft" and vacancy.remaining_openings <= 0:
            return Response({"success": False, "message": "This opportunity no longer has places available."}, status=409)

        payload = {key: getattr(application, key) for key in EDITABLE_APPLICATION_FIELDS}
        payload["date_of_birth"] = application.date_of_birth.isoformat() if application.date_of_birth else ""
        payload["parent_email"] = request.user.email
        docs = application.uploaded_documents.filter(is_deleted=False)
        answers, errors = validate_application_payload(
            data=payload, form_version=application.form_version, uploaded_documents=docs, vacancy=vacancy,
        )
        if errors:
            return Response({"success": False, "message": "Complete the required fields before submitting.", "errors": errors}, status=400)

        duplicate = AdmissionApplication.all_objects.filter(
            tenant=application.tenant, admission_intake=application.admission_intake, is_deleted=False,
            date_of_birth=payload.get("date_of_birth"), first_name__iexact=str(payload.get("first_name", "")).strip(),
            last_name__iexact=str(payload.get("last_name", "")).strip(),
        ).exclude(pk=application.pk).exclude(status__in=["withdrawn", "rejected", "draft"]).exists()
        for field in EDITABLE_APPLICATION_FIELDS:
            if field in payload:
                setattr(application, field, payload[field])
        application.parent_email = request.user.email
        application.answers = answers
        previous_status = application.status
        application.application_date = timezone.localdate()
        application.submitted_at = timezone.now()
        application.status = "pending"
        application.duplicate_flag = duplicate
        application.save()
        ApplicationEvent.objects.create(
            tenant=application.tenant, application=application, actor_applicant=request.user,
            action="submitted", from_status=previous_status,
            to_status="pending", visibility="applicant",
            message="Your application has been submitted for school review.",
        )
        return Response({
            "success": True,
            "message": "Application submitted.",
            "data": ApplicantApplicationSerializer(application).data,
            "possible_duplicate": duplicate,
        })


class ApplicantApplicationWithdrawView(APIView):
    authentication_classes = [ApplicantTokenAuthentication]
    permission_classes = [IsApplicant]

    @transaction.atomic
    def post(self, request, application_id):
        application = AdmissionApplication.all_objects.select_for_update(of=("self",)).select_related("vacancy").filter(
            pk=application_id, applicant=request.user, is_deleted=False,
        ).first()
        if not application:
            return Response({"success": False, "message": "Application not found."}, status=404)
        if application.status not in {"draft", "pending", "under_review", "info_requested", "waitlisted"}:
            return Response({"success": False, "message": "This application can no longer be withdrawn."}, status=409)
        previous = application.status
        application.status = "withdrawn"
        application.save(update_fields=["status", "updated_at"])
        ApplicationEvent.objects.create(
            tenant=application.tenant, application=application, actor_applicant=request.user,
            action="withdrawn", from_status=previous, to_status="withdrawn", visibility="applicant",
            message="You withdrew this application.",
        )
        return Response({"success": True, "message": "Application withdrawn.",
                         "data": ApplicantApplicationSerializer(application).data})


class ApplicantDocumentView(APIView):
    authentication_classes = [ApplicantTokenAuthentication]
    permission_classes = [IsApplicant]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, application_id):
        application = AdmissionApplication.all_objects.filter(
            pk=application_id, applicant=request.user, is_deleted=False,
        ).select_related("tenant").first()
        if not application:
            return Response({"success": False, "message": "Application not found."}, status=404)
        if application.status not in {"draft", "info_requested"}:
            return Response({"success": False, "message": "Documents can only be added to drafts or requested-information applications."}, status=409)
        upload = request.FILES.get("file")
        category = str(request.data.get("category", "")).strip().lower()
        if not upload or not category:
            return Response({"success": False, "message": "Choose a document category and file."}, status=400)
        if not application.form_version or category not in {d["key"] for d in application.form_version.required_documents}:
            return Response({"success": False, "message": "This document category is not part of the application form."}, status=400)
        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if upload.size <= 0 or upload.size > max_bytes:
            return Response({"success": False, "message": f"Files must be smaller than {settings.MAX_UPLOAD_SIZE_MB} MB."}, status=400)
        ext = Path(upload.name).suffix.lower()
        header = upload.read(8)
        upload.seek(0)
        content_type = ""
        if ext == ".pdf" and header.startswith(b"%PDF-"):
            content_type = "application/pdf"
        elif ext in {".jpg", ".jpeg", ".png"}:
            try:
                from PIL import Image
                image = Image.open(upload)
                image.verify()
                content_type = "image/png" if image.format == "PNG" and ext == ".png" else "image/jpeg" if image.format == "JPEG" and ext in {".jpg", ".jpeg"} else ""
            except Exception:
                content_type = ""
            finally:
                upload.seek(0)
        if not content_type:
            return Response({"success": False, "message": "Upload a valid PDF, JPEG, or PNG document."}, status=400)
        if application.uploaded_documents.filter(is_deleted=False, category=category).count() >= 5:
            return Response({"success": False, "message": "You can upload up to five files for this document category."}, status=400)
        digest = hashlib.sha256()
        for chunk in upload.chunks():
            digest.update(chunk)
        upload.seek(0)
        clean_name = os.path.basename(upload.name).replace("\\", "_")[:255]
        document = ApplicationDocument.objects.create(
            tenant=application.tenant,
            application=application,
            file=upload,
            category=category,
            original_name=clean_name,
            content_type=content_type,
            file_size=upload.size,
            sha256=digest.hexdigest(),
        )
        return Response({"success": True, "data": {
            "id": str(document.id), "category": document.category, "name": document.original_name,
            "status": document.status,
        }}, status=201)


class ApplicantDocumentDetailView(APIView):
    authentication_classes = [ApplicantTokenAuthentication]
    permission_classes = [IsApplicant]

    def delete(self, request, document_id):
        document = ApplicationDocument.all_objects.filter(
            pk=document_id, application__applicant=request.user, application__status="draft", is_deleted=False,
        ).first()
        if not document:
            return Response({"success": False, "message": "Document not found."}, status=404)
        document.file.delete(save=False)
        document.is_deleted = True
        document.save(update_fields=["is_deleted", "updated_at"])
        return Response({"success": True, "message": "Document removed."})


class ApplicantDocumentDownloadView(APIView):
    authentication_classes = [ApplicantTokenAuthentication]
    permission_classes = [IsApplicant]

    def get(self, request, document_id):
        document = ApplicationDocument.all_objects.filter(
            pk=document_id, application__applicant=request.user, is_deleted=False,
            application__is_deleted=False,
        ).first()
        if not document:
            return Response({"success": False, "message": "Document not found."}, status=404)
        return FileResponse(document.file.open("rb"), as_attachment=True, filename=os.path.basename(document.original_name))


class AdmissionIntakeViewSet(BaseModelViewSet):
    queryset = AdmissionIntake.objects.select_related("academic_year").prefetch_related("campuses")
    serializer_class = AdmissionIntakeSerializer
    permission_classes = [IsStaffMember, TenantActivePermission]
    required_feature_key = "admission_setup"
    search_fields = ["name", "academic_year__name"]
    filterset_fields = ["status", "academic_year"]

    def perform_create(self, serializer):
        if self.request.user.tenant is None:
            return super().perform_create(serializer)
        serializer.save(tenant=self.request.user.tenant, created_by=self.request.user, updated_by=self.request.user)


class AdmissionFormVersionViewSet(BaseModelViewSet):
    queryset = AdmissionFormVersion.objects.select_related("vacancy")
    serializer_class = AdmissionFormVersionSerializer
    permission_classes = [IsStaffMember, TenantActivePermission]
    required_feature_key = "admission_setup"
    filterset_fields = ["vacancy"]

    @transaction.atomic
    def perform_create(self, serializer):
        vacancy = serializer.validated_data["vacancy"]
        if self.request.user.tenant_id and vacancy.tenant_id != self.request.user.tenant_id:
            from rest_framework.exceptions import NotFound
            raise NotFound("Vacancy not found.")
        AdmissionVacancy.all_objects.select_for_update().get(pk=vacancy.pk)
        serializer.save(tenant=vacancy.tenant, created_by=self.request.user, updated_by=self.request.user)

    def perform_update(self, serializer):
        if serializer.instance.published_at:
            from rest_framework.exceptions import ValidationError
            raise ValidationError("Published form versions are immutable. Create a new version.")
        serializer.save(updated_by=self.request.user)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def publish(self, request, pk=None):
        form = self.get_object()
        if form.published_at:
            return Response({"success": True, "data": self.get_serializer(form).data})
        form.published_at = timezone.now()
        form.updated_by = request.user
        form.save(update_fields=["published_at", "updated_by", "updated_at"])
        return Response({"success": True, "message": "Application form published.", "data": self.get_serializer(form).data})

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def retire(self, request, pk=None):
        form = self.get_object()
        form.retired_at = timezone.now()
        form.updated_by = request.user
        form.save(update_fields=["retired_at", "updated_by", "updated_at"])
        return Response({"success": True, "message": "Form version retired. Existing drafts remain attached to it."})


class AdmissionConfigurationView(APIView):
    permission_classes = [IsAuthenticated, IsStaffMember, TenantActivePermission, RequiresFeature("admission_setup")]

    def get(self, request):
        tenant = request.user.tenant
        if tenant is None:
            return Response({"success": False, "message": "School context is required."}, status=403)
        if not tenant.has_feature("admission_setup"):
            return Response({"success": False, "message": "Admission setup access is not available."}, status=403)
        return Response({"success": True, "data": {
            "admissions_directory_enabled": tenant.admissions_directory_enabled,
            "campuses": list(Campus.objects.filter(tenant=tenant, is_active=True).values("id", "name", "city", "is_main")),
        }})

    def patch(self, request):
        tenant = request.user.tenant
        value = request.data.get("admissions_directory_enabled")
        if tenant is None or not isinstance(value, bool):
            return Response({"success": False, "message": "Set admissions_directory_enabled to true or false."}, status=400)
        if not tenant.has_feature("admission_setup"):
            return Response({"success": False, "message": "Admission setup access is not available."}, status=403)
        tenant.admissions_directory_enabled = value
        tenant.save(update_fields=["admissions_directory_enabled", "updated_at"])
        return Response({"success": True, "data": {"admissions_directory_enabled": value}})
