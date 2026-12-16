from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.admissions.views import (
    AdmittedStudentViewSet,
    AdmissionApplicationViewSet,
    AdmissionVacancyViewSet,
    PortalVacancyListView,
    PublicVacancyListView,
    StaffApplicationDocumentDownloadView,
    StaffApplicationDocumentReviewView,
)
from apps.admissions.portal_views import (
    AdmissionConfigurationView,
    AdmissionFormVersionViewSet,
    AdmissionIntakeViewSet,
    ApplicantApplicationDetailView,
    ApplicantApplicationListCreateView,
    ApplicantApplicationSubmitView,
    ApplicantApplicationWithdrawView,
    ApplicantCodeRequestView,
    ApplicantCodeVerifyView,
    ApplicantDocumentDetailView,
    ApplicantDocumentDownloadView,
    ApplicantDocumentView,
    ApplicantLogoutView,
    ApplicantMeView,
    PublicSchoolDetailView,
    PublicSchoolDirectoryView,
)

router = DefaultRouter()
router.register("applications", AdmissionApplicationViewSet, basename="admission-application")
router.register("admitted", AdmittedStudentViewSet, basename="admitted-student")
router.register("vacancies", AdmissionVacancyViewSet, basename="admission-vacancy")
router.register("intakes", AdmissionIntakeViewSet, basename="admission-intake")
router.register("form-versions", AdmissionFormVersionViewSet, basename="admission-form-version")

urlpatterns = [
    path("public/vacancies/", PublicVacancyListView.as_view(), name="admission-public-vacancies"),
    path("public/schools/", PublicSchoolDirectoryView.as_view(), name="admission-public-schools"),
    path("public/schools/<slug:slug>/", PublicSchoolDetailView.as_view(), name="admission-public-school-detail"),
    path("portal/vacancies/", PortalVacancyListView.as_view(), name="admission-portal-vacancies"),
    path("configuration/", AdmissionConfigurationView.as_view(), name="admission-configuration"),
    path("applicant-auth/request-code/", ApplicantCodeRequestView.as_view(), name="applicant-code-request"),
    path("applicant-auth/verify-code/", ApplicantCodeVerifyView.as_view(), name="applicant-code-verify"),
    path("applicant-auth/logout/", ApplicantLogoutView.as_view(), name="applicant-logout"),
    path("applicant/me/", ApplicantMeView.as_view(), name="applicant-me"),
    path("applicant/applications/", ApplicantApplicationListCreateView.as_view(), name="applicant-applications"),
    path("applicant/applications/<uuid:application_id>/", ApplicantApplicationDetailView.as_view(), name="applicant-application-detail"),
    path("applicant/applications/<uuid:application_id>/submit/", ApplicantApplicationSubmitView.as_view(), name="applicant-application-submit"),
    path("applicant/applications/<uuid:application_id>/withdraw/", ApplicantApplicationWithdrawView.as_view(), name="applicant-application-withdraw"),
    path("applicant/applications/<uuid:application_id>/documents/", ApplicantDocumentView.as_view(), name="applicant-application-documents"),
    path("applicant/documents/<uuid:document_id>/", ApplicantDocumentDetailView.as_view(), name="applicant-document-detail"),
    path("applicant/documents/<uuid:document_id>/download/", ApplicantDocumentDownloadView.as_view(), name="applicant-document-download"),
    path("applications/<uuid:application_id>/documents/<uuid:document_id>/download/", StaffApplicationDocumentDownloadView.as_view(), name="staff-application-document-download"),
    path("applications/<uuid:application_id>/documents/<uuid:document_id>/review/", StaffApplicationDocumentReviewView.as_view(), name="staff-application-document-review"),
    path("", include(router.urls)),
]
