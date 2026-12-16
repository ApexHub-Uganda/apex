"""Email one-time-code authentication for prospective school applicants."""
from __future__ import annotations

import hashlib
import secrets
from datetime import timedelta

from django.contrib.auth.hashers import check_password, make_password
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import BasePermission

from apps.admissions.models import ApplicantAccount, ApplicantSession, ApplicantVerificationCode

APPLICANT_SESSION_DAYS = 14
CODE_MINUTES = 10
MAX_CODE_ATTEMPTS = 5


class ApplicantTokenAuthentication(BaseAuthentication):
    keyword = "Applicant"

    def authenticate(self, request):
        header = request.headers.get("Authorization", "")
        if not header:
            return None
        parts = header.split()
        if len(parts) != 2 or parts[0] != self.keyword:
            return None
        token = parts[1]
        token_hash = ApplicantSession.digest(token)
        session = ApplicantSession.objects.select_related("applicant").filter(
            token_hash=token_hash,
            revoked_at__isnull=True,
            expires_at__gt=timezone.now(),
        ).first()
        if not session:
            raise AuthenticationFailed("Applicant session has expired. Verify your email to continue.")
        return session.applicant, session

    def authenticate_header(self, request):
        return self.keyword


class IsApplicant(BasePermission):
    def has_permission(self, request, view):
        return isinstance(request.user, ApplicantAccount)


def request_email_code(email: str, *, ip_address: str = "") -> bool:
    normalized = ApplicantAccount.normalize_email(email)
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    if not cache.add(f"applicant-code-email:{digest}", "1", timeout=60):
        return False

    now = timezone.now()
    if ApplicantVerificationCode.objects.filter(
        email=normalized, created_at__gte=now - timedelta(hours=1),
    ).count() >= 5:
        return False
    ApplicantVerificationCode.objects.filter(
        email=normalized, consumed_at__isnull=True,
    ).update(consumed_at=now)
    ApplicantVerificationCode.objects.filter(
        created_at__lt=now - timedelta(days=2),
    ).delete()

    code = f"{secrets.randbelow(1_000_000):06d}"
    ApplicantVerificationCode.objects.create(
        email=normalized,
        code_hash=make_password(code),
        expires_at=now + timedelta(minutes=CODE_MINUTES),
        ip_address=ip_address or None,
    )

    from apps.platform.services.integrations import EmailService

    EmailService.send(
        normalized,
        "Your Apex Hub applicant sign-in code",
        (
            f"Your Apex Hub sign-in code is {code}. It expires in {CODE_MINUTES} minutes.\n\n"
            "If you did not request this code, you can ignore this message."
        ),
        html_body=(
            "<p>Your Apex Hub sign-in code is:</p>"
            f"<p style='font-size:28px;font-weight:700;letter-spacing:6px'>{code}</p>"
            f"<p>This code expires in {CODE_MINUTES} minutes. If you did not request it, ignore this message.</p>"
        ),
        log_attempt=True,
    )
    return True


@transaction.atomic
def verify_email_code(email: str, code: str):
    normalized = ApplicantAccount.normalize_email(email)
    verification = ApplicantVerificationCode.objects.select_for_update().filter(
        email=normalized,
        consumed_at__isnull=True,
        expires_at__gt=timezone.now(),
    ).order_by("-created_at").first()
    if not verification or verification.attempts >= MAX_CODE_ATTEMPTS:
        return None

    verification.attempts += 1
    verification.consumed_at = timezone.now()
    if not check_password(str(code), verification.code_hash):
        verification.consumed_at = None
        if verification.attempts >= MAX_CODE_ATTEMPTS:
            verification.consumed_at = timezone.now()
        verification.save(update_fields=["attempts", "consumed_at"])
        return None
    verification.save(update_fields=["attempts", "consumed_at"])

    applicant, _ = ApplicantAccount.objects.get_or_create(email=normalized)
    applicant.verified_at = timezone.now()
    applicant.last_login_at = timezone.now()
    applicant.save(update_fields=["verified_at", "last_login_at"])

    raw_token = secrets.token_urlsafe(48)
    session = ApplicantSession.objects.create(
        applicant=applicant,
        token_hash=ApplicantSession.digest(raw_token),
        expires_at=timezone.now() + timedelta(days=APPLICANT_SESSION_DAYS),
    )
    return applicant, session, raw_token
