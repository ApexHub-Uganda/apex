"""Tenant-aware throttles for expensive, authenticated school workloads."""
from __future__ import annotations

from rest_framework.throttling import SimpleRateThrottle


class TenantReportRateThrottle(SimpleRateThrottle):
    """Apply one shared report request budget to each tenant.

    Authorization and tenant scoping must happen independently in the view.
    This throttle only limits workload; it is never an access-control check.
    """

    scope = "tenant_report"

    def get_cache_key(self, request, view):
        user = getattr(request, "user", None)
        tenant_id = getattr(user, "tenant_id", None) if user and user.is_authenticated else None
        if not tenant_id:
            # Report endpoints require a school account. Fail closed for an
            # unexpected anonymous or platform-wide request.
            return None
        return self.cache_format % {
            "scope": self.scope,
            "ident": str(tenant_id),
        }
