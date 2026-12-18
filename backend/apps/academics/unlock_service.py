"""Token-secured unlock workflow for altering previous (ended) academic periods."""
from __future__ import annotations

import secrets
from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.academics.models import AcademicYear, PeriodUnlockRequest, Term
from apps.academics.singleton import period_is_previous
from apps.core.constants import UserRole, normalize_role

UNLOCK_TOKEN_TTL_HOURS = 24


def _resolve_period_object(tenant, period_type: str, period_id):
    if period_type == PeriodUnlockRequest.PERIOD_ACADEMIC_YEAR:
        return AcademicYear.objects.filter(tenant=tenant, id=period_id, is_deleted=False).first()
    if period_type == PeriodUnlockRequest.PERIOD_TERM:
        return Term.objects.select_related("academic_year").filter(
            tenant=tenant, id=period_id, is_deleted=False,
        ).first()
    if period_type == PeriodUnlockRequest.PERIOD_EXAM_SESSION:
        from apps.examinations.models import ExaminationSession

        return ExaminationSession.objects.select_related("academic_year", "term").filter(
            tenant=tenant, id=period_id, is_deleted=False,
        ).first()
    return None


def _period_label(period_type: str, obj) -> str:
    if obj is None:
        return "Period"
    if period_type == PeriodUnlockRequest.PERIOD_TERM and getattr(obj, "academic_year", None):
        return f"{obj.name} ({obj.academic_year.name})"
    return str(getattr(obj, "name", "Period"))


def _period_action_url(period_type: str, period_id, token: str = "") -> str:
    base_map = {
        PeriodUnlockRequest.PERIOD_ACADEMIC_YEAR: "/school-admin/academics/years",
        PeriodUnlockRequest.PERIOD_TERM: "/school-admin/academics/terms",
        PeriodUnlockRequest.PERIOD_EXAM_SESSION: "/school-admin/examinations/sessions",
    }
    base = base_map.get(period_type, "/school-admin/academics/terms")
    if token:
        return f"{base}?unlock_token={token}&period_id={period_id}"
    return base


def extract_unlock_token(request) -> str:
    if request is None:
        return ""
    header = request.headers.get("X-Period-Unlock-Token") or request.META.get("HTTP_X_PERIOD_UNLOCK_TOKEN") or ""
    if header:
        return str(header).strip()
    data = getattr(request, "data", None)
    if isinstance(data, dict) and data.get("unlock_token"):
        return str(data.get("unlock_token")).strip()
    return str(request.query_params.get("unlock_token", "")).strip()


def verify_and_consume_unlock_token(
    *,
    tenant,
    user,
    period_type: str,
    period_id,
    token: str,
    consume: bool = True,
) -> PeriodUnlockRequest:
    if not token:
        raise PermissionDenied(
            "Previous periods cannot be altered directly. Submit an unlock request with a reason "
            "and use the approved unlock token to edit this record."
        )

    now = timezone.now()
    req = PeriodUnlockRequest.objects.filter(
        tenant=tenant,
        period_type=period_type,
        period_id=period_id,
        unlock_token=token,
        is_deleted=False,
    ).first()

    if req is None:
        raise PermissionDenied("Invalid period unlock token.")

    if req.status == PeriodUnlockRequest.STATUS_USED:
        raise PermissionDenied("This period unlock token has already been used.")

    if req.status != PeriodUnlockRequest.STATUS_APPROVED:
        raise PermissionDenied("This period unlock request is not approved.")

    if req.token_expires_at and req.token_expires_at < now:
        req.status = PeriodUnlockRequest.STATUS_EXPIRED
        req.save(update_fields=["status", "updated_at"])
        raise PermissionDenied("This period unlock token has expired. Request a new unlock.")

    is_admin = normalize_role(getattr(user, "role", "")) in (UserRole.SCHOOL_ADMIN, UserRole.SUPER_ADMIN)
    if req.requester_id != user.id and not is_admin:
        raise PermissionDenied("This unlock token was issued to a different user.")

    if consume:
        req.status = PeriodUnlockRequest.STATUS_USED
        req.used_at = now
        req.updated_by = user
        req.save(update_fields=["status", "used_at", "updated_by", "updated_at"])

    return req


def _notify_school_admins_of_unlock_request(unlock_req: PeriodUnlockRequest) -> None:
    from apps.accounts.models import User
    from apps.communication.models import Notification

    admins = User.objects.filter(
        tenant=unlock_req.tenant,
        role=UserRole.SCHOOL_ADMIN,
        is_active=True,
    )
    requester_name = unlock_req.requester.full_name or unlock_req.requester.email
    rows = [
        Notification(
            tenant=unlock_req.tenant,
            recipient=admin,
            title=f"Period unlock requested: {unlock_req.period_label}",
            message=(
                f"{requester_name} requested permission to edit previous "
                f"{unlock_req.get_period_type_display().lower()} “{unlock_req.period_label}”. "
                f"Reason: {unlock_req.reason}"
            ),
            notification_type="warning",
            action_url="/school-admin/settings/permissions",
            metadata={
                "kind": "period_unlock_request",
                "request_id": str(unlock_req.id),
                "period_type": unlock_req.period_type,
                "period_id": str(unlock_req.period_id),
            },
            created_by=unlock_req.requester,
            updated_by=unlock_req.requester,
        )
        for admin in admins
    ]
    if rows:
        Notification.objects.bulk_create(rows)


def _notify_requester_of_decision(unlock_req: PeriodUnlockRequest) -> None:
    from apps.communication.models import Notification

    if unlock_req.status == PeriodUnlockRequest.STATUS_APPROVED:
        title = f"Unlock approved: {unlock_req.period_label}"
        message = (
            f"Your request to alter “{unlock_req.period_label}” was approved. "
            "Open the period page to apply your edit before the token expires."
        )
        action_url = _period_action_url(unlock_req.period_type, unlock_req.period_id, unlock_req.unlock_token)
        notif_type = "success"
    else:
        title = f"Unlock declined: {unlock_req.period_label}"
        note = f" Note: {unlock_req.review_note}" if unlock_req.review_note else ""
        message = f"Your request to alter “{unlock_req.period_label}” was declined.{note}"
        action_url = _period_action_url(unlock_req.period_type, unlock_req.period_id)
        notif_type = "info"

    Notification.objects.create(
        tenant=unlock_req.tenant,
        recipient=unlock_req.requester,
        title=title,
        message=message,
        notification_type=notif_type,
        action_url=action_url,
        metadata={
            "kind": "period_unlock_decision",
            "request_id": str(unlock_req.id),
            "status": unlock_req.status,
            "period_type": unlock_req.period_type,
            "period_id": str(unlock_req.period_id),
        },
        created_by=unlock_req.reviewed_by,
        updated_by=unlock_req.reviewed_by,
    )


@transaction.atomic
def create_unlock_request(*, tenant, requester, period_type: str, period_id, reason: str) -> PeriodUnlockRequest:
    clean_reason = (reason or "").strip()
    if not clean_reason:
        raise ValidationError({"reason": "Please provide a reason explaining why this previous period needs to be altered."})

    obj = _resolve_period_object(tenant, period_type, period_id)
    if obj is None:
        raise ValidationError({"period_id": "Selected academic period was not found."})

    if not period_is_previous(period_type, obj):
        raise ValidationError({"period_id": "Only ended (previous) periods require an unlock request."})

    existing = PeriodUnlockRequest.objects.filter(
        tenant=tenant,
        requester=requester,
        period_type=period_type,
        period_id=obj.id,
        status=PeriodUnlockRequest.STATUS_PENDING,
        is_deleted=False,
    ).first()
    if existing is not None:
        raise ValidationError({"non_field_errors": ["You already have a pending unlock request for this period."]})

    unlock_req = PeriodUnlockRequest.objects.create(
        tenant=tenant,
        requester=requester,
        period_type=period_type,
        period_id=obj.id,
        period_label=_period_label(period_type, obj),
        reason=clean_reason,
        status=PeriodUnlockRequest.STATUS_PENDING,
        created_by=requester,
        updated_by=requester,
    )
    _notify_school_admins_of_unlock_request(unlock_req)
    return unlock_req


@transaction.atomic
def approve_unlock_request(*, unlock_req: PeriodUnlockRequest, reviewer, review_note: str = "") -> PeriodUnlockRequest:
    if unlock_req.status != PeriodUnlockRequest.STATUS_PENDING:
        raise ValidationError({"status": "Only pending unlock requests can be approved."})
    now = timezone.now()
    unlock_req.status = PeriodUnlockRequest.STATUS_APPROVED
    unlock_req.reviewed_by = reviewer
    unlock_req.reviewed_at = now
    unlock_req.review_note = (review_note or "").strip()
    unlock_req.unlock_token = secrets.token_urlsafe(32)
    unlock_req.token_expires_at = now + timedelta(hours=UNLOCK_TOKEN_TTL_HOURS)
    unlock_req.updated_by = reviewer
    unlock_req.save(update_fields=[
        "status", "reviewed_by", "reviewed_at", "review_note",
        "unlock_token", "token_expires_at", "updated_by", "updated_at",
    ])
    _notify_requester_of_decision(unlock_req)
    return unlock_req


@transaction.atomic
def reject_unlock_request(*, unlock_req: PeriodUnlockRequest, reviewer, review_note: str = "") -> PeriodUnlockRequest:
    if unlock_req.status != PeriodUnlockRequest.STATUS_PENDING:
        raise ValidationError({"status": "Only pending unlock requests can be rejected."})
    now = timezone.now()
    unlock_req.status = PeriodUnlockRequest.STATUS_REJECTED
    unlock_req.reviewed_by = reviewer
    unlock_req.reviewed_at = now
    unlock_req.review_note = (review_note or "").strip()
    unlock_req.updated_by = reviewer
    unlock_req.save(update_fields=[
        "status", "reviewed_by", "reviewed_at", "review_note", "updated_by", "updated_at",
    ])
    _notify_requester_of_decision(unlock_req)
    return unlock_req
