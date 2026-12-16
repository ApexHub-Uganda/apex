from __future__ import annotations

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.models import Class
from apps.admissions.models import AdmissionApplication, AdmissionVacancy, ApplicationEvent
from apps.admissions.serializers import (
    AdmitApplicationSerializer,
    AdmissionApplicationSerializer,
    AdmissionVacancySerializer,
    PublicAdmissionVacancySerializer,
)
from apps.admissions.services import admit_application, reject_application
from apps.core.constants import TenantStatus, UserRole
from apps.core.permissions import IsSchoolPortalUser, IsStaffMember, TenantActivePermission
from apps.core.views import BaseModelViewSet
from apps.admissions.portal_views import (
    AdmissionConfigurationView, AdmissionFormVersionViewSet, AdmissionIntakeViewSet,
    ApplicantApplicationDetailView, ApplicantApplicationListCreateView, ApplicantApplicationSubmitView,
    ApplicantApplicationWithdrawView,
    ApplicantCodeRequestView, ApplicantCodeVerifyView, ApplicantDocumentDetailView,
    ApplicantDocumentDownloadView, ApplicantDocumentView, ApplicantLogoutView, ApplicantMeView,
    PublicSchoolDetailView, PublicSchoolDirectoryView,
)


class AdmissionVacancyViewSet(BaseModelViewSet):
    required_feature_key = "admission_vacancies"
    queryset = AdmissionVacancy.objects.select_related("school_class", "academic_year")
    serializer_class = AdmissionVacancySerializer
    permission_classes = [IsStaffMember, TenantActivePermission]
    filterset_fields = ["is_active", "is_published", "show_on_landing", "show_on_parent_portal"]
    search_fields = ["title", "grade_levels", "description"]

    @action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        vacancy = self.get_object()
        vacancy.is_published = True
        vacancy.is_active = True
        vacancy.updated_by = request.user
        vacancy.save(update_fields=["is_published", "is_active", "updated_by", "updated_at"])
        return Response(
            {"success": True, "message": "Vacancy published.", "data": self.get_serializer(vacancy).data},
        )


class AdmissionApplicationViewSet(BaseModelViewSet):
    required_feature_key = "admissions"
    queryset = AdmissionApplication.objects.select_related(
        "student", "vacancy", "admitted_class", "campus",
    ).prefetch_related("uploaded_documents", "events")
    serializer_class = AdmissionApplicationSerializer
    permission_classes = [IsStaffMember, TenantActivePermission]
    filterset_fields = ["status", "vacancy", "grade_applied"]
    search_fields = ["first_name", "last_name", "parent_name", "parent_email", "grade_applied"]

    def get_queryset(self):
        qs = super().get_queryset()
        if getattr(self, "action", None) in {"list", "retrieve"}:
            qs = qs.exclude(status="draft")
        admitted_only = self.request.query_params.get("admitted_only")
        if admitted_only and str(admitted_only).lower() in ("1", "true", "yes"):
            return qs.filter(status="admitted")
        exclude_admitted = self.request.query_params.get("exclude_admitted")
        if exclude_admitted and str(exclude_admitted).lower() in ("1", "true", "yes"):
            return qs.exclude(status="admitted")
        return qs

    @transaction.atomic
    def perform_update(self, serializer):
        application = AdmissionApplication.all_objects.select_for_update().get(pk=serializer.instance.pk)
        old_status = application.status
        new_status = serializer.validated_data.get("status", old_status)
        if new_status == "admitted" and old_status != "admitted":
            from rest_framework.exceptions import ValidationError
            raise ValidationError({"status": "Use the admission action to create the learner record."})
        if application.vacancy_id and new_status != old_status:
            vacancy = AdmissionVacancy.all_objects.select_for_update().get(pk=application.vacancy_id)
            if new_status == "approved" and old_status != "approved":
                if vacancy.remaining_openings <= 0:
                    from rest_framework.exceptions import ValidationError
                    raise ValidationError({"status": "This vacancy no longer has an available place."})
                vacancy.reserved_count += 1
            elif old_status == "approved" and new_status != "approved":
                vacancy.reserved_count = max(0, vacancy.reserved_count - 1)
            vacancy.save(update_fields=["reserved_count", "updated_at"])
        serializer.instance = application
        serializer.save(updated_by=self.request.user)
        if new_status != old_status:
            ApplicationEvent.objects.create(
                tenant=application.tenant, application=application, created_by=self.request.user,
                action="status_changed", from_status=old_status, to_status=new_status,
                visibility="staff", message="Status updated by school staff.",
            )

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def admit(self, request, pk=None):
        application = self.get_object()
        if application.status == "admitted":
            return Response(
                {"success": False, "message": "Application is already admitted."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if application.applicant_id and application.status != "approved":
            return Response(
                {"success": False, "message": "Review and approve this application before creating a learner record."},
                status=status.HTTP_409_CONFLICT,
            )

        payload = AdmitApplicationSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        data = payload.validated_data

        school_class = None
        class_id = data.get("school_class")
        if class_id:
            school_class = Class.objects.filter(pk=class_id, tenant=application.tenant).first()
            if school_class is None:
                return Response(
                    {"success": False, "message": "Invalid class for this school."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        previous_status = application.status
        try:
            student = admit_application(
                application,
                school_class=school_class,
                admission_number=(data.get("admission_number") or "").strip() or None,
                user=request.user,
            )
        except ValueError as exc:
            return Response({"success": False, "message": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        application.refresh_from_db()
        ApplicationEvent.objects.create(
            tenant=application.tenant, application=application, created_by=request.user,
            action="enrolled", from_status=previous_status, to_status="admitted", visibility="applicant",
            message=f"Enrollment is complete. Admission number: {student.admission_number}.",
        )
        return Response({
            "success": True,
            "message": f"Applicant admitted as {student.admission_number}.",
            "data": self.get_serializer(application).data,
        })

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        application = self.get_object()
        if application.status == "admitted":
            return Response(
                {"success": False, "message": "Cannot reject an admitted application."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        previous = application.status
        reason = (request.data.get("reason") or "").strip()
        reject_application(application, reason=reason, user=request.user)
        application.refresh_from_db()
        ApplicationEvent.objects.create(
            tenant=application.tenant, application=application, created_by=request.user,
            action="decision", from_status=previous, to_status="rejected", visibility="applicant",
            message="The school has declined this application.",
        )
        return Response({
            "success": True,
            "message": "Application rejected.",
            "data": self.get_serializer(application).data,
        })

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def decide(self, request, pk=None):
        application = self.get_object()
        if application.status == "admitted":
            return Response({"success": False, "message": "An enrolled application cannot be changed."}, status=409)
        decision = str(request.data.get("decision", "")).strip()
        allowed = {"under_review", "info_requested", "approved", "rejected", "waitlisted"}
        if decision not in allowed:
            return Response({"success": False, "message": "Choose a supported application decision."}, status=400)
        public_message = str(request.data.get("message", "")).strip()[:2000]
        internal_note = str(request.data.get("internal_note", "")).strip()[:4000]
        if decision == "info_requested" and not public_message:
            return Response({"success": False, "message": "Include the information the applicant needs to provide."}, status=400)

        locked = AdmissionApplication.all_objects.select_for_update(of=("self",)).select_related("vacancy").get(pk=application.pk)
        previous = locked.status
        if locked.vacancy_id and decision != previous:
            vacancy = AdmissionVacancy.all_objects.select_for_update().get(pk=locked.vacancy_id)
            if decision == "approved" and previous != "approved":
                if vacancy.remaining_openings <= 0:
                    return Response({"success": False, "message": "This vacancy no longer has an available place."}, status=409)
                vacancy.reserved_count += 1
            elif previous == "approved" and decision != "approved":
                vacancy.reserved_count = max(0, vacancy.reserved_count - 1)
            vacancy.save(update_fields=["reserved_count", "updated_at"])
        locked.status = decision
        if internal_note:
            locked.notes = f"{locked.notes}\n\n{internal_note}".strip()
        locked.updated_by = request.user
        locked.save(update_fields=["status", "notes", "updated_by", "updated_at"])

        if internal_note:
            ApplicationEvent.objects.create(
                tenant=locked.tenant, application=locked, created_by=request.user,
                action="review_note", from_status=previous, to_status=decision,
                visibility="staff", message=internal_note,
            )
        applicant_text = public_message or {
            "under_review": "Your application is being reviewed by the school.",
            "approved": "The school has accepted your application. Please contact the school to complete enrollment.",
            "rejected": "The school has declined this application.",
            "waitlisted": "The school has placed your application on its waitlist.",
        }.get(decision, "")
        ApplicationEvent.objects.create(
            tenant=locked.tenant, application=locked, created_by=request.user,
            action="decision", from_status=previous, to_status=decision,
            visibility="applicant", message=applicant_text,
        )
        if previous != decision and locked.parent_email and applicant_text:
            recipient = locked.parent_email
            tenant = locked.tenant
            application_reference = locked.id

            def send_decision_email():
                try:
                    from apps.platform.services.integrations import EmailService
                    EmailService.send(
                        recipient,
                        f"Admission application update — {tenant.name}",
                        f"{applicant_text}\n\nApplication reference: {application_reference}",
                        tenant=tenant,
                    )
                except Exception:
                    logger.exception("Admission decision email could not be sent")

            transaction.on_commit(send_decision_email)
        return Response({"success": True, "message": "Application decision recorded.",
                         "data": self.get_serializer(locked).data})


class AdmittedStudentViewSet(AdmissionApplicationViewSet):
    """Read-only list of admitted applications for the admitted_students feature."""

    required_feature_key = "admitted_students"
    http_method_names = ["get", "head", "options"]

    def get_queryset(self):
        return super().get_queryset().filter(status="admitted")


class PublicVacancyListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        from django.db import models as db_models

        today = timezone.now().date()
        qs = AdmissionVacancy.all_objects.filter(
            is_deleted=False,
            is_active=True,
            is_published=True,
            show_on_landing=True,
            tenant__status=TenantStatus.ACTIVE,
            tenant__is_verified=True,
            tenant__is_suspended=False,
        ).select_related("tenant", "school_class").filter(
            Q(application_deadline__isnull=True) | Q(application_deadline__gte=today),
        ).annotate(
            remaining=db_models.F("openings_count") - db_models.F("filled_count") - db_models.F("reserved_count"),
        ).filter(remaining__gt=0).order_by("-created_at")[:50]

        data = PublicAdmissionVacancySerializer(qs, many=True).data
        return Response({"success": True, "data": {"vacancies": data}})


class StaffApplicationDocumentDownloadView(APIView):
    permission_classes = [IsStaffMember, TenantActivePermission]

    def get(self, request, application_id, document_id):
        import os
        from django.http import FileResponse
        from apps.admissions.models import ApplicationDocument

        if request.user.role != UserRole.SUPER_ADMIN and not request.user.tenant.has_feature("admissions"):
            return Response({"success": False, "message": "Admissions access is not available."}, status=403)
        document = ApplicationDocument.all_objects.filter(
            pk=document_id, application_id=application_id, tenant=request.user.tenant, is_deleted=False,
            application__is_deleted=False,
        ).first()
        if not document:
            return Response({"success": False, "message": "Document not found."}, status=404)
        return FileResponse(
            document.file.open("rb"), as_attachment=True,
            filename=os.path.basename(document.original_name),
        )


class StaffApplicationDocumentReviewView(APIView):
    permission_classes = [IsStaffMember, TenantActivePermission]

    @transaction.atomic
    def patch(self, request, application_id, document_id):
        from apps.admissions.models import ApplicationDocument

        if request.user.role != UserRole.SUPER_ADMIN and not request.user.tenant.has_feature("admissions"):
            return Response({"success": False, "message": "Admissions access is not available."}, status=403)
        document = ApplicationDocument.objects.filter(
            pk=document_id, application_id=application_id, tenant=request.user.tenant, is_deleted=False,
        ).select_related("application", "tenant").first()
        if not document:
            return Response({"success": False, "message": "Document not found."}, status=404)
        state = str(request.data.get("status", "")).strip()
        if state not in {"accepted", "rejected"}:
            return Response({"success": False, "message": "Choose accepted or rejected."}, status=400)
        note = str(request.data.get("reviewer_note", "")).strip()[:500]
        document.status = state
        document.reviewer_note = note
        document.updated_by = request.user
        document.save(update_fields=["status", "reviewer_note", "updated_by", "updated_at"])
        ApplicationEvent.objects.create(
            tenant=document.tenant, application=document.application, created_by=request.user,
            action="document_review", from_status=document.application.status, to_status=document.application.status,
            visibility="staff", message=f"{document.original_name}: {state}" + (f" — {note}" if note else ""),
        )
        return Response({"success": True, "data": {
            "id": str(document.id), "status": document.status, "reviewer_note": document.reviewer_note,
        }})


class PortalVacancyListView(APIView):
    """Published vacancies for authenticated portal users (e.g. parent dashboards)."""

    permission_classes = [IsAuthenticated, IsSchoolPortalUser, TenantActivePermission]

    def get(self, request):
        tenant = request.user.tenant
        if tenant is None or not tenant.has_feature("admission_vacancies"):
            return Response({"success": True, "data": {"vacancies": []}})
        from django.db import models as db_models

        today = timezone.now().date()
        qs = AdmissionVacancy.objects.filter(
            tenant=tenant,
            is_active=True,
            is_published=True,
            show_on_parent_portal=True,
        ).select_related("school_class").filter(
            Q(application_deadline__isnull=True) | Q(application_deadline__gte=today),
        ).annotate(
            remaining=db_models.F("openings_count") - db_models.F("filled_count") - db_models.F("reserved_count"),
        ).filter(remaining__gt=0).order_by("-created_at")

        data = AdmissionVacancySerializer(qs, many=True).data
        return Response({"success": True, "data": {"vacancies": data}})
