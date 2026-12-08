"""Cached reference exchange rates for the supported Apex currencies."""
from __future__ import annotations

import json
import math
from urllib.error import URLError
from urllib.request import Request, urlopen

from django.core.cache import cache


CURRENCY_CODES = ("UGX", "USD", "KES", "RWF", "TZS")
FRESH_CACHE_SECONDS = 60 * 60
STALE_CACHE_SECONDS = 7 * 24 * 60 * 60
REQUEST_TIMEOUT_SECONDS = 5
FRANKFURTER_RATES_URL = "https://api.frankfurter.dev/v2/rates"


class CurrencyRatesUnavailable(Exception):
    """Raised when neither a live nor a cached rate set is available."""


def _cache_key(base: str, kind: str) -> str:
    return f"platform:currency-rates:{kind}:{base}"


def _safe_cache_get(key: str) -> dict | None:
    try:
        return cache.get(key)
    except Exception:
        return None


def _safe_cache_set(key: str, payload: dict, timeout: int) -> None:
    try:
        cache.set(key, payload, timeout)
    except Exception:
        pass


def _load_live_rates(base: str) -> dict:
    quotes = ",".join(code for code in CURRENCY_CODES if code != base)
    request = Request(
        f"{FRANKFURTER_RATES_URL}?base={base}&quotes={quotes}",
        headers={"User-Agent": "ApexHub/1.0"},
    )
    with urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
        rows = json.loads(response.read().decode("utf-8"))
    if not isinstance(rows, list):
        raise CurrencyRatesUnavailable("Frankfurter returned an invalid rate payload.")

    rates = {base: 1.0}
    dates = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        quote = row.get("quote")
        rate = row.get("rate")
        if row.get("base") != base or quote not in CURRENCY_CODES:
            continue
        try:
            numeric_rate = float(rate)
        except (TypeError, ValueError):
            continue
        if not math.isfinite(numeric_rate) or numeric_rate <= 0:
            continue
        rates[quote] = numeric_rate
        if row.get("date"):
            dates.append(row["date"])

    if len(rates) != len(CURRENCY_CODES):
        raise CurrencyRatesUnavailable("Frankfurter returned an incomplete rate set.")

    return {
        "base": base,
        "rates": rates,
        "as_of": min(dates) if dates else None,
        "source": "Frankfurter",
    }


def get_currency_rates(base: str) -> dict:
    """Return supported cross-rates, using stale cached data during outages."""
    base = (base or "").upper()
    if base not in CURRENCY_CODES:
        raise ValueError("Unsupported base currency.")

    fresh_key = _cache_key(base, "fresh")
    cached = _safe_cache_get(fresh_key)
    if isinstance(cached, dict) and isinstance(cached.get("rates"), dict):
        return {**cached, "stale": False}

    try:
        payload = _load_live_rates(base)
    except (CurrencyRatesUnavailable, URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as exc:
        stale = _safe_cache_get(_cache_key(base, "stale"))
        if isinstance(stale, dict) and isinstance(stale.get("rates"), dict):
            return {**stale, "stale": True}
        raise CurrencyRatesUnavailable("Exchange rates are temporarily unavailable.") from exc

    _safe_cache_set(fresh_key, payload, FRESH_CACHE_SECONDS)
    _safe_cache_set(_cache_key(base, "stale"), payload, STALE_CACHE_SECONDS)
    return {**payload, "stale": False}