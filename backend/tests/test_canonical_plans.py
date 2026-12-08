"""Canonical subscription tier enforcement."""
from __future__ import annotations

import uuid
from decimal import Decimal

import pytest
from django.core.management import call_command
from rest_framework import status
from rest_framework.exceptions import ValidationError

from apps.core.constants import PlanSlug
from apps.analytics.services import _sum_by_currency
from apps.subscriptions.canonical_plans import ensure_canonical_plans, prune_orphan_plans
from apps.subscriptions.models import Plan, Subscription
from apps.subscriptions.serializers import PlanSerializer


@pytest.mark.django_db
class TestCanonicalPlans:
    def test_plan_currency_is_limited_and_editable_after_subscription(self, tenant):
        currency_field = PlanSerializer().fields["currency"]
        for currency in ("UGX", "USD", "KES", "RWF", "TZS"):
            assert currency_field.run_validation(currency) == currency
        with pytest.raises(ValidationError):
            currency_field.run_validation("EUR")

        plan = Plan.objects.create(
            name="Currency test",
            slug=f"currency-test-{uuid.uuid4().hex[:8]}",
            currency="USD",
            price_monthly=Decimal("10.00"),
        )
        Subscription.objects.create(
            id=uuid.uuid4(),
            tenant=tenant,
            plan=plan,
            status="active",
        )
        serializer = PlanSerializer(plan, data={"currency": "KES"}, partial=True)

        assert serializer.is_valid(), serializer.errors
        serializer.save()
        plan.refresh_from_db()
        assert plan.currency == "KES"

        other_plan = Plan.objects.create(
            name="Second currency test",
            slug=f"currency-test-{uuid.uuid4().hex[:8]}",
            currency="RWF",
            price_monthly=Decimal("20.00"),
        )
        Subscription.objects.create(id=uuid.uuid4(), tenant=tenant, plan=other_plan, status="active")
        totals = _sum_by_currency(
            Subscription.objects.filter(
                tenant=tenant,
                status="active",
                plan__in=[plan, other_plan],
            ),
            "plan__price_monthly",
            "plan__currency",
        )

        assert totals == [
            {"currency": "KES", "amount": 10.0},
            {"currency": "RWF", "amount": 20.0},
        ]

    def test_api_blocks_plan_creation(self, api_client, super_admin):
        api_client.force_authenticate(user=super_admin)
        response = api_client.post(
            "/api/v1/subscriptions/plans/manage/",
            {
                "name": "Mystery Plan",
                "slug": "mystery-plan",
                "price_monthly": "10.00",
                "price_yearly": "100.00",
            },
            format="json",
        )

        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED
        assert response.data["error"]["code"] == "plan_creation_disabled"
        assert not Plan.objects.filter(slug="mystery-plan").exists()

    def test_ensure_canonical_plans_upserts_only_four_tiers(self, db):
        ensure_canonical_plans(seed_features=False)

        slugs = set(Plan.objects.filter(slug__in=[
            PlanSlug.FREE_TRIAL,
            PlanSlug.BASIC,
            PlanSlug.PREMIUM,
            PlanSlug.PREMIUM_PLUS,
        ]).values_list("slug", flat=True))

        assert slugs == {
            PlanSlug.FREE_TRIAL,
            PlanSlug.BASIC,
            PlanSlug.PREMIUM,
            PlanSlug.PREMIUM_PLUS,
        }

    def test_prune_orphan_plans_removes_test_artifacts(self, db):
        Plan.objects.create(name="Scoping Plan", slug="scoping-plan", is_active=True)
        ensure_canonical_plans(seed_features=False)

        result = prune_orphan_plans(dry_run=False)

        assert any(row["slug"] == "scoping-plan" for row in result["deleted"])
        assert not Plan.objects.filter(slug="scoping-plan").exists()
        assert Plan.objects.filter(slug=PlanSlug.BASIC).exists()

    def test_management_command_prunes_orphans(self, db):
        Plan.objects.create(name="HR RBAC Plan", slug="hr-rbac", is_active=True)
        ensure_canonical_plans(seed_features=False)

        call_command("ensure_canonical_plans", "--prune")

        assert not Plan.objects.filter(slug="hr-rbac").exists()
        assert Plan.objects.count() == 4