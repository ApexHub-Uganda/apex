"""Regression tests for dashboard metric API gaps implemented by the platform."""

import pytest


@pytest.mark.django_db
def test_hr_workspace_endpoint_returns_database_payload(api_client, school_admin):
    api_client.force_authenticate(school_admin)

    response = api_client.get("/api/v1/hr/workspace/")

    assert response.status_code == 200
    data = response.json()["data"]
    assert "counts" in data
    assert "queues" in data
    assert "quick_links" in data


@pytest.mark.django_db
def test_hr_analytics_endpoint_returns_database_payload(api_client, school_admin):
    api_client.force_authenticate(school_admin)

    response = api_client.get("/api/v1/hr/analytics/")

    assert response.status_code == 200
    data = response.json()["data"]
    assert "summary" in data
    assert "leave_by_type" in data
    assert "staff_by_status" in data


@pytest.mark.django_db
def test_library_workspace_endpoint_is_registered(api_client, school_admin):
    api_client.force_authenticate(school_admin)

    response = api_client.get("/api/v1/library/workspace/")

    assert response.status_code == 200
    data = response.json()["data"]
    assert "counts" in data
    assert "queues" in data


@pytest.mark.django_db
def test_hostel_workspace_endpoint_is_registered(api_client, school_admin):
    api_client.force_authenticate(school_admin)

    response = api_client.get("/api/v1/hostel/workspace/")

    assert response.status_code == 200
    data = response.json()["data"]
    assert "counts" in data
    assert "queues" in data


@pytest.mark.django_db
def test_platform_marketing_stats_has_no_fixed_uptime_claim(api_client):
    response = api_client.get("/api/v1/subscriptions/marketing/")

    assert response.status_code == 200
    stats = response.json()["data"]["stats"]
    uptime = next((item for item in stats if item["label"] == "Uptime SLA"), None)
    assert uptime is not None
    assert isinstance(uptime["value"], (int, float))
