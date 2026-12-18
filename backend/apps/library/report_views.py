"""Library report API endpoints."""
from __future__ import annotations

from datetime import datetime

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle
from rest_framework.views import APIView

from apps.core.exports import csv_attachment_response, rows_from_summary
from apps.core.permissions import IsStaffMember, RequiresFeature, TenantActivePermission
from apps.core.throttles import TenantReportRateThrottle
from apps.library.reports import build_library_reports


class LibraryReportsView(APIView):
    permission_classes = [IsAuthenticated, IsStaffMember, TenantActivePermission]
    throttle_classes = [AnonRateThrottle, UserRateThrottle, TenantReportRateThrottle]

    def get_permissions(self):
        perms = super().get_permissions()
        perms.append(RequiresFeature("library_reports")())
        return perms

    def get(self, request):
        tenant = request.user.tenant
        if tenant is None:
            return Response({"success": True, "data": {"rows": [], "totals": {}}})

        report_type = request.query_params.get("type", "circulation")
        start_date = request.query_params.get("start_date")
        end_date = request.query_params.get("end_date")
        export_format = request.query_params.get("format", "json")

        try:
            parsed_start = datetime.strptime(start_date, "%Y-%m-%d").date() if start_date else None
            parsed_end = datetime.strptime(end_date, "%Y-%m-%d").date() if end_date else None
        except ValueError:
            return Response({"success": False, "message": "Dates must use YYYY-MM-DD format."}, status=400)
        if parsed_start and parsed_end and parsed_start > parsed_end:
            return Response({"success": False, "message": "Start date must be on or before end date."}, status=400)
        if report_type not in {"circulation", "overdue", "fines", "inventory", "reservations"}:
            return Response({"success": False, "message": "Unknown library report type."}, status=400)
        data = build_library_reports(
            tenant=tenant,
            report_type=report_type,
            start_date=parsed_start,
            end_date=parsed_end,
        )
        data["currency"] = tenant.currency
        data["rows"] = [
            {**row, "currency": tenant.currency}
            for row in data.get("rows") or []
        ]
        if "total_amount" in (data.get("totals") or {}):
            data["totals"]["currency"] = tenant.currency

        if export_format == "csv":
            rows = data.get("rows") or []
            if not rows and data.get("totals"):
                rows = rows_from_summary(data["totals"])
            return csv_attachment_response(
                rows=rows,
                filename=f"library-{report_type}.csv",
            )

        return Response({"success": True, "data": data})
