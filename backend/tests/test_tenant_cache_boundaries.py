from __future__ import annotations

from types import SimpleNamespace

import pytest
from django.core.cache import cache
from django.test import SimpleTestCase
from rest_framework.test import APIRequestFactory

from apps.core.throttles import TenantReportRateThrottle
from apps.subscriptions.services import (
    CATALOG_CACHE,
    PLAN_FLAGS_CACHE,
    TENANT_FLAGS_CACHE,
    invalidate_all_subscription_caches,
)
from apps.tenants.role_permissions import TENANT_ROLE_PERMS_CACHE


class TenantReportThrottleKeyTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.factory = APIRequestFactory()

    def tearDown(self):
        cache.clear()

    def _key(self, tenant_id, user_id):
        request = self._request(tenant_id, user_id)
        return TenantReportRateThrottle().get_cache_key(request, None)

    def _request(self, tenant_id, user_id):
        request = self.factory.get("/api/v1/analytics/reports/")
        request.user = SimpleNamespace(is_authenticated=True, tenant_id=tenant_id, id=user_id)
        return request

    def test_report_budget_is_shared_by_users_in_a_tenant(self):
        self.assertEqual(self._key("school-a", 1), self._key("school-a", 2))

    def test_report_budget_is_separate_between_tenants(self):
        self.assertNotEqual(self._key("school-a", 1), self._key("school-b", 1))

    def test_one_tenant_cannot_consume_another_tenants_budget(self):
        for user_id in range(20):
            self.assertTrue(
                TenantReportRateThrottle().allow_request(
                    self._request("school-a", user_id), None,
                ),
            )

        self.assertFalse(
            TenantReportRateThrottle().allow_request(self._request("school-a", 21), None),
        )
        self.assertTrue(
            TenantReportRateThrottle().allow_request(self._request("school-b", 1), None),
        )


@pytest.mark.django_db
def test_subscription_invalidation_targets_tenant_keys_without_clearing_throttles(tenant, plan):
    second_tenant = type(tenant).objects.create(
        name="Second Test School",
        code="TEST2",
        email="school2@test.edu",
        status="active",
        is_verified=True,
    )
    tenant_a_key = TENANT_FLAGS_CACHE.format(tenant_id=tenant.id)
    tenant_b_key = TENANT_FLAGS_CACHE.format(tenant_id=second_tenant.id)
    role_key = TENANT_ROLE_PERMS_CACHE.format(tenant_id=tenant.id)
    plan_key = PLAN_FLAGS_CACHE.format(plan_id=plan.id)
    cache.set(tenant_a_key, {"tenant": "a"}, 60)
    cache.set(tenant_b_key, {"tenant": "b"}, 60)
    cache.set(role_key, {"roles": "a"}, 60)
    cache.set(plan_key, {"plan": "cached"}, 60)
    cache.set(CATALOG_CACHE, ["cached"], 60)
    cache.set("throttle:test:tenant-a", [1], 60)

    invalidate_all_subscription_caches()

    assert cache.get(tenant_a_key) is None
    assert cache.get(tenant_b_key) is None
    assert cache.get(role_key) is None
    assert cache.get(plan_key) is None
    assert cache.get(CATALOG_CACHE) is None
    assert cache.get("throttle:test:tenant-a") == [1]
