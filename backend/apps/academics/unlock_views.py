"""API views for previous-period unlock requests."""
from __future__ import annotations

from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.models import PeriodUnlockRequest
from apps.academics.unlock_service import (
    approve_unlock_request,
    create_unlock_request,
    reject_unlock_request,
)
from apps.core.permissions import IsSchoolAdmin, IsStaffMember, TenantActivePermission
from apps.tenants.role_permissions import user_is_school_admin


def _serialize_unlock_request(req: PeriodUnlockRequest, *, include_token: bool) -> dict:
    return {
        "id": str(req.id),
        "period_type": req.period_type,
        "period_type_label": req.get_period_type_display(),
        "period_id": str(req.period_id),
        "period_label": req.period_label,
        "requester_id": str(req.requester_id),
        "requester_name": req.requester.full_name or req.requester.email,
        "requester_role": req.requester.role,
        "reason": req.reason,
        "status": req.status,
        "reviewed_by_name": (
            (req.reviewed_by.full_name or req.reviewed_by.email)
            if req.reviewed_by_id else None
        ),
        "reviewed_at": req.reviewed_at.isoformat() if req.reviewed_at else None,
        "review_note": req.review_note,
        "unlock_token": req.unlock_token if include_token and req.status == PeriodUnlockRequest.STATUS_APPROVED else None,
        "token_expires_at": req.token_expires_at.isoformat() if req.token_expires_at else None,
        "created_at": req.created_at.isoformat(),
    }


class PeriodUnlockRequestListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsStaffMember, TenantActivePermission]

    def get(self, request):
        tenant = request.user.tenant
        if tenant is None:
            return Response({"success": True, "data": {"pending_count": 0, "requests": []}})

        now = timezone.now()
        PeriodUnlockRequest.objects.filter(
            tenant=tenant,
            status=PeriodUnlockRequest.STATUS_APPROVED,
            token_expires_at__lt=now,
            is_deleted=False,
        ).update(status=PeriodUnlockRequest.STATUS_EXPIRED)

        is_admin = user_is_school_admin(request.user)
        qs = PeriodUnlockRequest.objects.filter(
            tenant=tenant, is_deleted=False,
        ).select_related("requester", "reviewed_by")

        if not is_admin:
            qs = qs.filter(requester=request.user)

        status_filter = request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)

        period_type = request.query_params.get("period_type")
        if period_type:
            qs = qs.filter(period_type=period_type)

        pending_count = PeriodUnlockRequest.objects.filter(
            tenant=tenant,
            status=PeriodUnlockRequest.STATUS_PENDING,
            is_deleted=False,
        ).count() if is_admin else qs.filter(status=PeriodUnlockRequest.STATUS_PENDING).count()

        rows = [
            _serialize_unlock_request(req, include_token=(req.requester_id == request.user.id or is_admin))
            for req in qs[:100]
        ]
        return Response({
            "success": True,
            "data": {
                "pending_count": pending_count,
                "requests": rows,
            },
        })

    def post(self, request):
        unlock_req = create_unlock_request(
            tenant=request.user.tenant,
            requester=request.user,
            period_type=request.data.get("period_type", ""),
            period_id=request.data.get("period_id"),
            reason=request.data.get("reason", ""),
        )
        return Response(
            {
                "success": True,
                "message": "Unlock request submitted to school admin.",
                "data": _serialize_unlock_request(unlock_req, include_token=False),
            },
            status=status.HTTP_201_CREATED,
        )


class PeriodUnlockRequestApproveView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin, TenantActivePermission]

    def post(self, request, pk):
        unlock_req = PeriodUnlockRequest.objects.filter(
            tenant=request.user.tenant, id=pk, is_deleted=False,
        ).select_related("requester", "reviewed_by").first()
        if unlock_req is None:
            return Response({"success": False, "message": "Unlock request not found."}, status=404)

        updated = approve_unlock_request(
            unlock_req=unlock_req,
            reviewer=request.user,
            review_note=request.data.get("review_note", ""),
        )
        return Response({
            "success": True,
            "message": "Period unlock approved and token issued.",
            "data": _serialize_unlock_request(updated, include_token=True),
        })


class PeriodUnlockRequestRejectView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin, TenantActivePermission]

    def post(self, request, pk):
        unlock_req = PeriodUnlockRequest.objects.filter(
            tenant=request.user.tenant, id=pk, is_deleted=False,
        ).select_related("requester", "reviewed_by").first()
        if unlock_req is None:
            return Response({"success": False, "message": "Unlock request not found."}, status=404)

        updated = reject_unlock_request(
            unlock_req=unlock_req,
            reviewer=request.user,
            review_note=request.data.get("review_note", ""),
        )
        return Response({
            "success": True,
            "message": "Period unlock request declined.",
            "data": _serialize_unlock_request(updated, include_token=False),
        })
