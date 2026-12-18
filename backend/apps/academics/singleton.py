"""Academic year / term / exam session constraints, current-period uniqueness, and previous-period guards."""
from __future__ import annotations

from django.db.models import Case, IntegerField, Q, Value, When
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.academics.models import AcademicYear, Term
from apps.examinations.constants import (
    EXAMINATION_SESSION_ACTIVE,
    EXAMINATION_SESSION_CLOSED,
    EXAMINATION_SESSION_PLANNED,
)


def _today():
    return timezone.now().date()


def record_is_active(*, end_date, is_current: bool = False) -> bool:
    """True while the period has not ended or is explicitly marked current."""
    if is_current:
        return True
    return bool(end_date and end_date >= _today())


def get_active_academic_year(tenant):
    if tenant is None:
        return None
    today = _today()
    return (
        AcademicYear.objects.filter(tenant=tenant, is_deleted=False)
        .filter(Q(is_current=True) | Q(start_date__lte=today, end_date__gte=today))
        .order_by("-is_current", "-start_date")
        .first()
    )


def get_active_term(tenant, *, academic_year=None):
    if tenant is None:
        return None
    today = _today()
    qs = Term.objects.filter(tenant=tenant, is_deleted=False).select_related("academic_year")
    if academic_year is not None:
        qs = qs.filter(academic_year=academic_year)
    return (
        qs.filter(Q(is_current=True) | Q(start_date__lte=today, end_date__gte=today))
        .order_by("-is_current", "-start_date")
        .first()
    )


def exam_session_is_open(session) -> bool:
    """True when an exam session is still open for marks entry."""
    if session is None or session.status == EXAMINATION_SESSION_CLOSED:
        return False
    if session.status == EXAMINATION_SESSION_ACTIVE:
        return True
    today = _today()
    return bool(session.end_date and session.end_date >= today)


def get_active_examination_session(tenant):
    """Return the school's open exam period."""
    if tenant is None:
        return None
    from apps.examinations.models import ExaminationSession

    today = _today()
    return (
        ExaminationSession.objects.filter(tenant=tenant, is_deleted=False)
        .exclude(status=EXAMINATION_SESSION_CLOSED)
        .filter(
            Q(status=EXAMINATION_SESSION_ACTIVE)
            | Q(status=EXAMINATION_SESSION_PLANNED, end_date__gte=today)
            | Q(end_date__gte=today)
        )
        .select_related("academic_year", "term")
        .order_by(
            models_order_active_first(),
            "-start_date",
        )
        .first()
    )


def models_order_active_first():
    return Case(
        When(status=EXAMINATION_SESSION_ACTIVE, then=Value(0)),
        default=Value(1),
        output_field=IntegerField(),
    )


def period_is_previous(period_type: str, instance) -> bool:
    """
    True when a period has ended and is subject to previous-period lock.

    Exam sessions are completely exempted while open; they only become previous/locked
    once BOTH the exam session has ended AND its parent term / academic year has ended.
    """
    if instance is None:
        return False
    today = _today()

    if period_type == "academic_year":
        return bool(not instance.is_current and instance.end_date and instance.end_date < today)

    if period_type == "term":
        return bool(not instance.is_current and instance.end_date and instance.end_date < today)

    if period_type == "examination_session":
        if exam_session_is_open(instance):
            return False
        session_ended = instance.status == EXAMINATION_SESSION_CLOSED or bool(
            instance.end_date and instance.end_date < today
        )
        if not session_ended:
            return False
        if instance.term_id and instance.term is not None:
            return period_is_previous("term", instance.term)
        if instance.academic_year_id and instance.academic_year is not None:
            return period_is_previous("academic_year", instance.academic_year)
        return False

    return False


def validate_academic_year_payload(*, tenant, attrs: dict, instance=None) -> None:
    start_date = attrs.get("start_date", getattr(instance, "start_date", None))
    end_date = attrs.get("end_date", getattr(instance, "end_date", None))
    is_current = attrs.get("is_current", getattr(instance, "is_current", False))

    if start_date and end_date and start_date > end_date:
        raise ValidationError({"end_date": "End date cannot be earlier than start date."})

    if is_current and tenant is not None:
        today = _today()
        if not (start_date and end_date and start_date <= today <= end_date):
            raise ValidationError({
                "is_current": (
                    "Only an academic year whose dates cover today "
                    f"({today:%d %b %Y}) can be marked as current."
                ),
            })
        existing = AcademicYear.objects.filter(
            tenant=tenant, is_deleted=False, is_current=True,
        )
        if instance is not None:
            existing = existing.exclude(pk=instance.pk)
        other = existing.first()
        if other is not None:
            raise ValidationError({
                "is_current": (
                    f"Only one academic year can be current at a time. "
                    f"End or unmark “{other.name}” first."
                ),
            })


def validate_term_payload(*, tenant, attrs: dict, instance=None) -> None:
    academic_year = attrs.get("academic_year", getattr(instance, "academic_year", None))
    start_date = attrs.get("start_date", getattr(instance, "start_date", None))
    end_date = attrs.get("end_date", getattr(instance, "end_date", None))
    is_current = attrs.get("is_current", getattr(instance, "is_current", False))

    if start_date and end_date and start_date > end_date:
        raise ValidationError({"end_date": "End date cannot be earlier than start date."})

    if academic_year is not None and start_date and end_date:
        if start_date < academic_year.start_date or end_date > academic_year.end_date:
            raise ValidationError({
                "start_date": (
                    f"Term dates must fall within academic year “{academic_year.name}” "
                    f"({academic_year.start_date:%d %b %Y} – {academic_year.end_date:%d %b %Y})."
                ),
            })

    if is_current and tenant is not None:
        today = _today()
        if not (start_date and end_date and start_date <= today <= end_date):
            raise ValidationError({
                "is_current": (
                    "Only a term whose dates cover today "
                    f"({today:%d %b %Y}) can be marked as current."
                ),
            })
        if academic_year is not None and not academic_year.is_current:
            raise ValidationError({
                "is_current": (
                    f"Academic year “{academic_year.name}” must be marked as current "
                    "before marking one of its terms as current."
                ),
            })
        existing = Term.objects.filter(
            tenant=tenant, is_deleted=False, is_current=True,
        )
        if instance is not None:
            existing = existing.exclude(pk=instance.pk)
        other = existing.first()
        if other is not None:
            raise ValidationError({
                "is_current": (
                    f"Only one term can be current at a time. "
                    f"End or unmark “{other.name}” first."
                ),
            })


def academic_year_creation_blocked(tenant) -> tuple[bool, AcademicYear | None]:
    # Planning future/next academic years is allowed while one is current.
    return False, None


def term_creation_blocked(tenant) -> tuple[bool, Term | None]:
    # Planning future/next terms is allowed while one is current.
    return False, None


def examination_session_creation_blocked(tenant) -> tuple[bool, object | None]:
    # Planning future exam sessions is allowed; only one session can be active at a time.
    return False, None


def assert_can_create_academic_year(tenant) -> None:
    return None


def assert_can_create_term(tenant) -> None:
    return None


def assert_can_create_examination_session(tenant) -> None:
    return None


def assert_active_term_for_timetable(tenant) -> Term:
    active = get_active_term(tenant)
    if active is None:
        raise ValidationError({
            "non_field_errors": [
                "No active academic term. Create or activate a term before adding timetable entries.",
            ],
        })
    return active


def build_singleton_list_meta(*, tenant, kind: str) -> dict:
    if kind == "academic_year":
        active = get_active_academic_year(tenant)
        label = "academic year"
    elif kind == "term":
        active = get_active_term(tenant)
        label = "term"
    elif kind in ("examination_session", "exam_period", "exam_session"):
        kind = "examination_session"
        active = get_active_examination_session(tenant)
        label = "exam period"
    else:
        return {}

    if active is None:
        return {
            "active_record": None,
            "creation_locked": False,
            "lock_reason": "",
            "singleton_type": kind,
            "school_admin_can_manage": False,
            "can_mutate": False,
            "can_edit": False,
            "can_delete": False,
        }

    if kind == "term":
        active_payload = {
            "id": str(active.id),
            "name": active.name,
            "academic_year": str(active.academic_year_id),
            "academic_year_name": active.academic_year.name,
            "term_number": active.term_number,
            "start_date": active.start_date.isoformat(),
            "end_date": active.end_date.isoformat(),
            "is_current": active.is_current,
        }
    elif kind == "examination_session":
        active_payload = {
            "id": str(active.id),
            "name": active.name,
            "academic_year": str(active.academic_year_id) if active.academic_year_id else None,
            "academic_year_name": active.academic_year.name if active.academic_year_id else "",
            "term": str(active.term_id) if active.term_id else None,
            "term_name": active.term.name if active.term_id else "",
            "start_date": active.start_date.isoformat(),
            "end_date": active.end_date.isoformat(),
            "status": active.status,
            "is_current": active.status == EXAMINATION_SESSION_ACTIVE,
        }
    else:
        active_payload = {
            "id": str(active.id),
            "name": active.name,
            "start_date": active.start_date.isoformat(),
            "end_date": active.end_date.isoformat(),
            "is_current": active.is_current,
        }

    return {
        "active_record": active_payload,
        "creation_locked": False,
        "lock_reason": "",
        "singleton_type": kind,
        "school_admin_can_manage": False,
        "can_mutate": False,
        "can_edit": False,
        "can_delete": False,
    }
