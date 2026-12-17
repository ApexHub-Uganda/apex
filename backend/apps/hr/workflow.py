"""HR approval and review workflows."""
from __future__ import annotations

from django.db import models, transaction
from django.utils import timezone

from apps.hr.constants import (
    LEAVE_APPROVED,
    LEAVE_PENDING,
    LEAVE_REJECTED,
    REVIEW_DRAFT,
    REVIEW_SUBMITTED,
)
from apps.hr.models import Leave, LeaveBalance, LeaveType, PerformanceReview
from apps.hr.scoping import user_can_manage_leave_requests, user_can_manage_performance_reviews


class HRWorkflowError(Exception):
    def __init__(self, message: str, *, code: str = "hr_workflow_error"):
        self.message = message
        self.code = code
        super().__init__(message)


@transaction.atomic
def create_leave_request(*, tenant, staff, user, leave_type: str, start_date, end_date, reason: str) -> Leave:
    """Create a pending tenant-scoped request using inclusive calendar-day counting."""
    from apps.hr.constants import LEAVE_PENDING

    if staff.tenant_id != tenant.id:
        raise HRWorkflowError("Employee does not belong to this school.", code="invalid_staff")
    if end_date < start_date:
        raise HRWorkflowError("End date must be on or after the start date.", code="invalid_dates")
    if start_date.year != end_date.year:
        raise HRWorkflowError("A leave request must be within one calendar year.", code="cross_year_leave")
    if Leave.objects.filter(
        tenant=tenant,
        staff=staff,
        is_deleted=False,
        status__in=[LEAVE_PENDING, LEAVE_APPROVED],
        start_date__lte=end_date,
        end_date__gte=start_date,
    ).exists():
        raise HRWorkflowError("This request overlaps another pending or approved leave.", code="overlapping_leave")

    normalized_type = (leave_type or "").strip().lower()
    config = LeaveType.objects.filter(tenant=tenant, is_deleted=False, is_active=True).filter(
        models.Q(code__iexact=normalized_type) | models.Q(name__iexact=normalized_type)
    ).first()
    if not normalized_type:
        raise HRWorkflowError("Leave type is required.", code="missing_leave_type")
    if config is None and not normalized_type in {"annual", "sick", "maternity", "paternity", "unpaid", "other"}:
        raise HRWorkflowError("Choose an active leave type configured by the school.", code="invalid_leave_type")

    days = (end_date - start_date).days + 1
    leave = Leave.objects.create(
        tenant=tenant,
        staff=staff,
        leave_type=normalized_type[:20],
        leave_type_ref=config,
        start_date=start_date,
        end_date=end_date,
        days=days,
        reason=(reason or "").strip(),
        status=LEAVE_PENDING,
        created_by=user,
        updated_by=user,
    )
    return leave


@transaction.atomic
def approve_leave(*, leave: Leave, user) -> Leave:
    if not user_can_manage_leave_requests(user, leave.tenant):
        raise HRWorkflowError("Leave request write permission required.", code="forbidden_approve")
    leave = Leave.objects.select_for_update().select_related("staff", "leave_type_ref").get(pk=leave.pk)
    if leave.status != LEAVE_PENDING:
        raise HRWorkflowError("Only pending leave requests can be approved.", code="invalid_status")
    if Leave.objects.filter(
        tenant=leave.tenant,
        staff=leave.staff,
        is_deleted=False,
        status=LEAVE_APPROVED,
        start_date__lte=leave.end_date,
        end_date__gte=leave.start_date,
    ).exclude(pk=leave.pk).exists():
        raise HRWorkflowError("An approved leave now overlaps these dates.", code="overlapping_leave")
    if leave.leave_type_ref_id:
        balance, _ = LeaveBalance.objects.select_for_update().get_or_create(
            tenant=leave.tenant,
            staff=leave.staff,
            leave_type=leave.leave_type_ref,
            year=leave.start_date.year,
            defaults={"allocated_days": leave.leave_type_ref.max_days_per_year},
        )
        if leave.leave_type_ref.max_days_per_year:
            balance.allocated_days = leave.leave_type_ref.max_days_per_year
            if balance.used_days + leave.days > balance.allocated_days + balance.adjusted_days:
                raise HRWorkflowError("The configured leave balance is insufficient.", code="insufficient_leave_balance")
        balance.used_days += leave.days
        balance.updated_by = user
        balance.save(update_fields=["allocated_days", "used_days", "updated_by", "updated_at"])
    leave.status = LEAVE_APPROVED
    leave.approved_by = user
    leave.approval_date = timezone.localdate()
    leave.rejection_reason = ""
    leave.updated_by = user
    leave.save(update_fields=[
        "status", "approved_by", "approval_date", "rejection_reason", "updated_by", "updated_at",
    ])
    return leave


@transaction.atomic
def reject_leave(*, leave: Leave, user, reason: str = "") -> Leave:
    if not user_can_manage_leave_requests(user, leave.tenant):
        raise HRWorkflowError("Leave request write permission required.", code="forbidden_reject")
    leave = Leave.objects.select_for_update().get(pk=leave.pk)
    if leave.status != LEAVE_PENDING:
        raise HRWorkflowError("Only pending leave requests can be rejected.", code="invalid_status")
    leave.status = LEAVE_REJECTED
    leave.approved_by = user
    leave.approval_date = timezone.localdate()
    leave.rejection_reason = (reason or "").strip()
    leave.updated_by = user
    leave.save(update_fields=[
        "status", "approved_by", "approval_date", "rejection_reason", "updated_by", "updated_at",
    ])
    return leave


@transaction.atomic
def withdraw_leave(*, leave: Leave, user) -> Leave:
    """Allow the owner to withdraw a pending request, or admin to cancel it."""
    from apps.hr.constants import LEAVE_CANCELLED

    leave = Leave.objects.select_for_update().get(pk=leave.pk)
    staff = getattr(user, "staff_profile", None)
    if leave.status != LEAVE_PENDING:
        raise HRWorkflowError("Only pending leave can be withdrawn.", code="invalid_status")
    if not (user_can_manage_leave_requests(user, leave.tenant) or (staff and staff.pk == leave.staff_id)):
        raise HRWorkflowError("Only the requester or an authorized HR user can withdraw leave.", code="forbidden_withdraw")
    leave.status = LEAVE_CANCELLED
    leave.updated_by = user
    leave.save(update_fields=["status", "updated_by", "updated_at"])
    return leave


@transaction.atomic
def bulk_leave_action(*, tenant, user, action: str, leave_ids: list) -> dict:
    if action not in {"approve", "reject"}:
        raise HRWorkflowError("Invalid bulk action.", code="invalid_action")
    if not user_can_manage_leave_requests(user, tenant):
        raise HRWorkflowError("Leave request write permission required.", code="forbidden")

    leaves = list(
        Leave.objects.filter(
            tenant=tenant,
            is_deleted=False,
            id__in=leave_ids,
            status=LEAVE_PENDING,
        )
    )
    if not leaves:
        raise HRWorkflowError("No pending leave requests found.", code="not_found")

    processed = []
    for leave in leaves:
        if action == "approve":
            approve_leave(leave=leave, user=user)
        else:
            reject_leave(leave=leave, user=user, reason="Bulk rejection")
        processed.append(str(leave.id))

    return {"processed": processed, "count": len(processed)}


@transaction.atomic
def submit_performance_review(*, review: PerformanceReview, user) -> PerformanceReview:
    if not user_can_manage_performance_reviews(user, review.tenant):
        raise HRWorkflowError("Performance review write permission required.", code="forbidden_submit")
    if review.status != REVIEW_DRAFT:
        raise HRWorkflowError("Only draft reviews can be submitted.", code="invalid_status")
    review.status = REVIEW_SUBMITTED
    review.submitted_at = timezone.now()
    review.updated_by = user
    review.save(update_fields=["status", "submitted_at", "updated_by", "updated_at"])
    return review
