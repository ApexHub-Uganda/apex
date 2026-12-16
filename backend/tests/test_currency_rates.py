"""Currency-rate endpoint behavior and outage fallback tests."""
from __future__ import annotations

import json
from io import BytesIO
from unittest.mock import patch
from urllib.error import URLError

import pytest
from django.core.cache import cache

from apps.platform.services.currency_rates import CURRENCY_CODES, get_currency_rates


def _frankfurter_response(base="USD"):
    rows = [
        {"base": base, "quote": quote, "rate": 100.0 + index, "date": "2026-12-08"}
        for index, quote in enumerate(CURRENCY_CODES)
        if quote != base
    ]
    return BytesIO(json.dumps(rows).encode("utf-8"))


def _fallback_response(base="UGX"):
    payload = {
        "result": "success",
        "base_code": base,
        "time_last_update_utc": "Wed, 09 Dec 2026 00:02:32 +0000",
        "rates": {code: 1.0 if code == base else 0.5 for code in CURRENCY_CODES},
    }
    return BytesIO(json.dumps(payload).encode("utf-8"))


def setup_function():
    cache.clear()


def test_currency_rates_returns_validated_frankfurter_rates():
    with patch("apps.platform.services.currency_rates.urlopen", return_value=_frankfurter_response()):
        payload = get_currency_rates("USD")

    assert payload["base"] == "USD"
    assert set(payload["rates"]) == set(CURRENCY_CODES)
    assert payload["rates"]["USD"] == 1.0
    assert payload["as_of"] == "2026-12-08"
    assert payload["stale"] is False


def test_currency_rates_uses_fallback_provider_when_frankfurter_fails():
    with patch(
        "apps.platform.services.currency_rates.urlopen",
        side_effect=[URLError("primary offline"), _fallback_response()],
    ):
        payload = get_currency_rates("UGX")

    assert payload["base"] == "UGX"
    assert set(payload["rates"]) == set(CURRENCY_CODES)
    assert payload["source"] == "ExchangeRate-API"
    assert payload["stale"] is False


def test_currency_rates_uses_stale_cache_when_provider_fails():
    with patch("apps.platform.services.currency_rates.urlopen", return_value=_frankfurter_response()):
        cached = get_currency_rates("USD")
    cache.delete("platform:currency-rates:fresh:USD")

    with patch("apps.platform.services.currency_rates.urlopen", side_effect=URLError("offline")):
        stale = get_currency_rates("USD")

    assert stale["rates"] == cached["rates"]
    assert stale["stale"] is True


def test_currency_rates_rejects_unsupported_base():
    with pytest.raises(ValueError):
        get_currency_rates("EUR")


def test_currency_rates_still_works_when_cache_backend_fails():
    with (
        patch("apps.platform.services.currency_rates.cache.get", side_effect=RuntimeError("cache offline")),
        patch("apps.platform.services.currency_rates.cache.set", side_effect=RuntimeError("cache offline")),
        patch("apps.platform.services.currency_rates.urlopen", return_value=_frankfurter_response()),
    ):
        payload = get_currency_rates("USD")

    assert payload["rates"]["USD"] == 1.0
    assert payload["stale"] is False


def test_currency_rates_endpoint_rejects_unsupported_base(api_client):
    response = api_client.get("/api/v1/platform/currency-rates/", {"base": "EUR"})
    assert response.status_code == 400


def test_currency_rates_endpoint_uses_fallback_provider(api_client):
    with patch(
        "apps.platform.services.currency_rates.urlopen",
        side_effect=[URLError("primary offline"), _fallback_response()],
    ):
        response = api_client.get("/api/v1/platform/currency-rates/", {"base": "UGX"})

    assert response.status_code == 200
    assert response.data["source"] == "ExchangeRate-API"
    assert set(response.data["rates"]) == set(CURRENCY_CODES)


def test_currency_rates_endpoint_returns_unavailable_without_cache(api_client):
    with patch("apps.platform.services.currency_rates.urlopen", side_effect=URLError("offline")):
        response = api_client.get("/api/v1/platform/currency-rates/", {"base": "USD"})

    assert response.status_code == 503
    assert response.data["rates"] == {}