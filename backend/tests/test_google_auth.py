"""Google Identity Services integration tests; Google's verifier is mocked."""
from __future__ import annotations

import pytest
from django.core.cache import cache
from django.test import override_settings

from apps.accounts.models import GoogleAuthNonce, GoogleIdentity, LoginHistory, User
from apps.core.constants import UserRole


CLIENT_ID = "test-web-client.apps.googleusercontent.com"
CLIENT_ORIGIN = "http://localhost:3000"


@pytest.fixture(autouse=True)
def clear_auth_cache():
    cache.clear()


def _nonce(api_client, *, intent="signin", user=None):
    if user:
        api_client.force_authenticate(user=user)
    path = "/api/v1/auth/google/link-nonce/" if intent == "link" else "/api/v1/auth/google/nonce/"
    response = api_client.get(path)
    assert response.status_code == 200
    return response.data["data"]["nonce"]


def _mock_google_token(monkeypatch, claims=None, error=None):
    from google.oauth2 import id_token
    from types import SimpleNamespace

    def verify(_raw, _request, *, audience, clock_skew_in_seconds):
        assert audience == CLIENT_ID
        assert clock_skew_in_seconds == 120
        if error:
            raise error
        return dict(claims or {})

    monkeypatch.setattr(id_token, "verify_oauth2_token", verify)
    monkeypatch.setattr(
        "apps.accounts.google_auth.requests.post",
        lambda *_args, **_kwargs: SimpleNamespace(status_code=200, json=lambda: {"id_token": "mock-signed-id-token"}),
    )


def _google_post(api_client, path, state):
    return api_client.post(
        path,
        {"code": "mock-authorization-code", "state": state},
        format="json",
        HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        HTTP_ORIGIN=CLIENT_ORIGIN,
    )


def _claims(nonce, *, sub="google-sub-123", email="admin@test.edu", **overrides):
    claims = {
        "iss": "https://accounts.google.com",
        "aud": CLIENT_ID,
        "sub": sub,
        "email": email,
        "email_verified": True,
        "nonce": nonce,
        "exp": 4_000_000_000,
    }
    claims.update(overrides)
    return claims


@pytest.mark.django_db
@override_settings(GOOGLE_CLIENT_ID=CLIENT_ID, GOOGLE_CLIENT_SECRET="test-secret", CORS_ALLOWED_ORIGINS=[CLIENT_ORIGIN], MAINTENANCE_MODE=False)
def test_linked_google_identity_uses_existing_user_roles_and_tenant(api_client, school_admin, monkeypatch):
    GoogleIdentity.objects.create(
        user=school_admin, provider="google", provider_user_id="google-sub-123",
        email_at_linking=school_admin.email,
    )
    tenant_id, role = school_admin.tenant_id, school_admin.role
    nonce = _nonce(api_client)
    _mock_google_token(monkeypatch, _claims(nonce))

    response = _google_post(api_client, "/api/v1/auth/google/", nonce)

    assert response.status_code == 200
    assert response.data["user"]["id"] == str(school_admin.id)
    assert response.data["user"]["role"] == role == UserRole.SCHOOL_ADMIN
    assert school_admin.tenant_id == tenant_id
    assert response.data["access"] and response.data["refresh"]
    assert LoginHistory.objects.filter(user=school_admin, success=True).exists()
    assert GoogleAuthNonce.objects.filter(consumed_at__isnull=False).exists()


@pytest.mark.django_db
@override_settings(GOOGLE_CLIENT_ID=CLIENT_ID, GOOGLE_CLIENT_SECRET="test-secret", CORS_ALLOWED_ORIGINS=[CLIENT_ORIGIN], MAINTENANCE_MODE=False)
def test_existing_email_without_link_is_not_auto_linked_or_created(api_client, school_admin, monkeypatch):
    nonce = _nonce(api_client)
    _mock_google_token(monkeypatch, _claims(nonce))

    response = _google_post(api_client, "/api/v1/auth/google/", nonce)

    assert response.status_code == 403
    assert "sign in with your current method" in response.data["message"]
    assert GoogleIdentity.objects.count() == 0
    assert User.objects.filter(email__iexact=school_admin.email).count() == 1
    assert LoginHistory.objects.filter(email=school_admin.email, success=False).exists()


@pytest.mark.django_db
@override_settings(GOOGLE_CLIENT_ID=CLIENT_ID, GOOGLE_CLIENT_SECRET="test-secret", CORS_ALLOWED_ORIGINS=[CLIENT_ORIGIN], MAINTENANCE_MODE=False)
def test_unknown_google_user_does_not_create_apex_account(api_client, monkeypatch):
    nonce = _nonce(api_client)
    _mock_google_token(monkeypatch, _claims(nonce, sub="unregistered-sub", email="new@example.com"))

    response = _google_post(api_client, "/api/v1/auth/google/", nonce)

    assert response.status_code == 403
    assert User.objects.filter(email__iexact="new@example.com").count() == 0
    assert GoogleIdentity.objects.count() == 0


@pytest.mark.django_db
@override_settings(GOOGLE_CLIENT_ID=CLIENT_ID, GOOGLE_CLIENT_SECRET="test-secret", CORS_ALLOWED_ORIGINS=[CLIENT_ORIGIN], MAINTENANCE_MODE=False)
def test_google_link_requires_authenticated_same_email_and_is_idempotent(api_client, school_admin, monkeypatch):
    nonce = _nonce(api_client, intent="link", user=school_admin)
    _mock_google_token(monkeypatch, _claims(nonce))

    first = _google_post(api_client, "/api/v1/auth/google/link/", nonce)
    second_nonce = _nonce(api_client, intent="link", user=school_admin)
    _mock_google_token(monkeypatch, _claims(second_nonce))
    second = _google_post(api_client, "/api/v1/auth/google/link/", second_nonce)

    assert first.status_code == 201
    assert second.status_code == 200
    assert GoogleIdentity.objects.filter(user=school_admin, provider_user_id="google-sub-123").count() == 1


@pytest.mark.django_db
@override_settings(GOOGLE_CLIENT_ID=CLIENT_ID, GOOGLE_CLIENT_SECRET="test-secret", CORS_ALLOWED_ORIGINS=[CLIENT_ORIGIN], MAINTENANCE_MODE=False)
def test_google_link_rejects_different_email_and_identity_owned_by_another_user(api_client, school_admin, teacher_user, monkeypatch):
    nonce = _nonce(api_client, intent="link", user=school_admin)
    _mock_google_token(monkeypatch, _claims(nonce, email="different@example.com"))
    mismatch = _google_post(api_client, "/api/v1/auth/google/link/", nonce)
    assert mismatch.status_code == 400
    assert GoogleIdentity.objects.count() == 0

    GoogleIdentity.objects.create(
        user=teacher_user, provider="google", provider_user_id="google-sub-123",
        email_at_linking=teacher_user.email,
    )
    next_nonce = _nonce(api_client, intent="link", user=school_admin)
    _mock_google_token(monkeypatch, _claims(next_nonce))
    conflict = _google_post(api_client, "/api/v1/auth/google/link/", next_nonce)
    assert conflict.status_code == 409
    assert GoogleIdentity.objects.filter(provider_user_id="google-sub-123").count() == 1


@pytest.mark.django_db
@override_settings(GOOGLE_CLIENT_ID=CLIENT_ID, GOOGLE_CLIENT_SECRET="test-secret", CORS_ALLOWED_ORIGINS=[CLIENT_ORIGIN], MAINTENANCE_MODE=False)
@pytest.mark.parametrize("claims", [
    {"iss": "https://evil.example", "aud": CLIENT_ID, "sub": "s", "email": "a@example.com", "email_verified": True},
    {"iss": "https://accounts.google.com", "aud": "wrong-client", "sub": "s", "email": "a@example.com", "email_verified": True},
    {"iss": "https://accounts.google.com", "aud": CLIENT_ID, "sub": "s", "email": "a@example.com", "email_verified": False},
    {"iss": "https://accounts.google.com", "aud": CLIENT_ID, "email": "a@example.com", "email_verified": True},
])
def test_invalid_issuer_audience_or_required_claims_are_rejected(api_client, claims, monkeypatch):
    nonce = _nonce(api_client)
    claims = {**claims, "nonce": nonce}
    _mock_google_token(monkeypatch, claims)

    response = _google_post(api_client, "/api/v1/auth/google/", nonce)

    assert response.status_code == 401
    if claims.get("aud") == "wrong-client":
        assert "different OAuth client" in response.data["message"]
    elif claims.get("iss") == "https://evil.example":
        assert "unrecognized issuer" in response.data["message"]
    else:
        assert "verified email" in response.data["message"]


@pytest.mark.django_db
@override_settings(GOOGLE_CLIENT_ID=CLIENT_ID, GOOGLE_CLIENT_SECRET="test-secret", CORS_ALLOWED_ORIGINS=[CLIENT_ORIGIN], MAINTENANCE_MODE=False)
@pytest.mark.parametrize("error", [ValueError("expired"), ValueError("bad signature"), RuntimeError("verifier failure")])
def test_expired_or_invalid_google_tokens_are_rejected(api_client, error, monkeypatch):
    nonce = _nonce(api_client)
    _mock_google_token(monkeypatch, error=error)

    response = _google_post(api_client, "/api/v1/auth/google/", nonce)

    assert response.status_code == 401
    if str(error) == "expired":
        assert "appears expired" in response.data["message"]
    elif str(error) == "bad signature":
        assert "signature or format" in response.data["message"]
    else:
        assert "could not validate" in response.data["message"]


@pytest.mark.django_db
@override_settings(GOOGLE_CLIENT_ID=CLIENT_ID, GOOGLE_CLIENT_SECRET="test-secret", CORS_ALLOWED_ORIGINS=[CLIENT_ORIGIN], MAINTENANCE_MODE=False)
def test_google_verifier_audience_exception_is_reported_as_client_mismatch(api_client, monkeypatch, caplog):
    from google.auth.exceptions import InvalidValue

    nonce = _nonce(api_client)
    _mock_google_token(monkeypatch, error=InvalidValue("Token has wrong audience private-claim-detail"))

    response = _google_post(api_client, "/api/v1/auth/google/", nonce)

    assert response.status_code == 401
    assert "different OAuth client" in response.data["message"]
    assert "private-claim-detail" not in caplog.text


@pytest.mark.django_db
@override_settings(GOOGLE_CLIENT_ID=CLIENT_ID, GOOGLE_CLIENT_SECRET="test-secret", CORS_ALLOWED_ORIGINS=[CLIENT_ORIGIN], MAINTENANCE_MODE=False)
def test_google_code_exchange_logs_only_sanitized_redirect_mismatch(api_client, monkeypatch, caplog):
    from types import SimpleNamespace

    nonce = _nonce(api_client)
    monkeypatch.setattr(
        "apps.accounts.google_auth.requests.post",
        lambda *_args, **_kwargs: SimpleNamespace(
            status_code=400,
            json=lambda: {"error": "redirect_uri_mismatch", "error_description": "not logged"},
        ),
    )

    response = _google_post(api_client, "/api/v1/auth/google/", nonce)

    assert response.status_code == 401
    assert "Authorized redirect URIs" in response.data["message"]
    assert "redirect_uri_mismatch" in caplog.text
    assert "not logged" not in caplog.text


@pytest.mark.django_db
@override_settings(GOOGLE_CLIENT_ID=CLIENT_ID, GOOGLE_CLIENT_SECRET="test-secret", CORS_ALLOWED_ORIGINS=[CLIENT_ORIGIN], MAINTENANCE_MODE=False)
def test_google_code_exchange_reports_invalid_client_without_exposing_provider_details(api_client, monkeypatch, caplog):
    from types import SimpleNamespace

    nonce = _nonce(api_client)
    monkeypatch.setattr(
        "apps.accounts.google_auth.requests.post",
        lambda *_args, **_kwargs: SimpleNamespace(
            status_code=401,
            json=lambda: {"error": "invalid_client", "error_description": "do not expose this"},
        ),
    )

    response = _google_post(api_client, "/api/v1/auth/google/", nonce)

    assert response.status_code == 401
    assert "client ID and secret" in response.data["message"]
    assert "invalid_client" in caplog.text
    assert "do not expose this" not in caplog.text


@pytest.mark.django_db
@override_settings(GOOGLE_CLIENT_ID=CLIENT_ID, GOOGLE_CLIENT_SECRET="test-secret", CORS_ALLOWED_ORIGINS=[CLIENT_ORIGIN], MAINTENANCE_MODE=False)
def test_google_exchange_explains_missing_proxy_header(api_client):
    nonce = _nonce(api_client)
    response = api_client.post(
        "/api/v1/auth/google/",
        {"code": "single-use-code", "state": nonce},
        format="json",
        HTTP_ORIGIN=CLIENT_ORIGIN,
    )

    assert response.status_code == 401
    assert "X-Requested-With" in response.data["message"]


@pytest.mark.django_db
@override_settings(GOOGLE_CLIENT_ID=CLIENT_ID, GOOGLE_CLIENT_SECRET="test-secret", CORS_ALLOWED_ORIGINS=[CLIENT_ORIGIN], MAINTENANCE_MODE=False)
def test_google_challenge_is_single_use_and_intent_bound(api_client, monkeypatch):
    nonce = _nonce(api_client)
    _mock_google_token(monkeypatch, _claims(nonce))
    first = _google_post(api_client, "/api/v1/auth/google/", nonce)
    replay = _google_post(api_client, "/api/v1/auth/google/", nonce)

    assert first.status_code == 403
    assert replay.status_code == 401
    assert User.objects.filter(email__iexact="admin@test.edu").count() == 0


@pytest.mark.django_db
@override_settings(GOOGLE_CLIENT_ID="", MAINTENANCE_MODE=False)
def test_missing_google_configuration_fails_gracefully(api_client):
    response = api_client.get("/api/v1/auth/google/nonce/")
    assert response.status_code == 503
    assert response.data["message"] == "Google sign-in is not configured."
