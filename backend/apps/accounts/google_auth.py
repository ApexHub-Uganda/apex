"""Google OpenID token verification and Apex Hub account resolution."""
from __future__ import annotations

import hashlib
import logging
import secrets
from datetime import timedelta

import requests
from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from apps.accounts.models import GoogleAuthNonce, GoogleIdentity, LoginHistory, User
from apps.accounts.serializers import CustomTokenObtainPairSerializer, UserSerializer
from apps.core.constants import UserRole, normalize_role
from apps.core.mixins import get_client_ip
from apps.core.permissions import TenantActivePermission

logger = logging.getLogger(__name__)

NONCE_TTL_SECONDS = 300
GOOGLE_TOKEN_CLOCK_SKEW_SECONDS = 120
UNLINKED_ACCOUNT_MESSAGE = (
    "Google sign-in is not linked to an Apex Hub account. If you already have an account, "
    "sign in with your current method and link Google from Profile → Security. "
    "Google sign-up is not enabled."
)


def _new_nonce(intent: str) -> str:
    GoogleAuthNonce.objects.filter(created_at__lt=timezone.now() - timedelta(days=2)).delete()
    for _ in range(3):
        nonce = secrets.token_urlsafe(32)
        nonce_hash = hashlib.sha256(nonce.encode("utf-8")).hexdigest()
        try:
            GoogleAuthNonce.objects.create(
                nonce_hash=nonce_hash,
                intent=intent,
                expires_at=timezone.now() + timedelta(seconds=NONCE_TTL_SECONDS),
            )
            return nonce
        except IntegrityError:
            continue
    raise RuntimeError("Unable to create a Google authentication challenge.")


@transaction.atomic
def _consume_nonce(nonce: str, expected_intent: str) -> bool:
    nonce_hash = hashlib.sha256(nonce.encode("utf-8")).hexdigest()
    challenge = GoogleAuthNonce.objects.select_for_update().filter(nonce_hash=nonce_hash).first()
    if not challenge or challenge.intent != expected_intent or challenge.expires_at <= timezone.now() or challenge.consumed_at:
        return False
    challenge.consumed_at = timezone.now()
    challenge.save(update_fields=["consumed_at"])
    return True


def _verified_google_claims(raw_token: str) -> dict:
    """Verify a Google signed ID token and its identity claims."""
    client_id = getattr(settings, "GOOGLE_CLIENT_ID", "").strip()
    if not client_id:
        logger.error("Google sign-in is unavailable because GOOGLE_CLIENT_ID is not configured.")
        raise ValueError("Google sign-in is not configured. Contact your Apex Hub administrator.")
    if not isinstance(raw_token, str) or not raw_token or len(raw_token) > 16384:
        logger.warning("Google ID token verification failed (missing_or_invalid_token).")
        raise ValueError("Google did not return a usable identity token. Refresh the page and try again.")

    try:
        from google.auth.transport import requests as google_requests
        from google.oauth2 import id_token

        claims = id_token.verify_oauth2_token(
            raw_token,
            google_requests.Request(),
            audience=client_id,
            # Google and application hosts can differ by a small amount even when
            # NTP is enabled. Keep strict signature/audience/expiry checks while
            # tolerating at most two minutes of issuance/expiration skew.
            clock_skew_in_seconds=GOOGLE_TOKEN_CLOCK_SKEW_SECONDS,
        )
    except Exception as exc:
        failure_type = type(exc).__name__
        # Google-auth and PyJWT surface claim/format failures as several exception
        # classes. Classify only safe categories; never log or return the exception
        # message because it may contain token claims.
        failure_detail = str(exc).lower()
        if "audience" in failure_detail or failure_type == "InvalidAudienceError":
            failure_category = "audience_mismatch"
        elif "issuer" in failure_detail or failure_type == "InvalidIssuerError":
            failure_category = "issuer_mismatch"
        elif any(word in failure_detail for word in ("expired", "too early", "clock", "issued at")) or failure_type in {
            "ExpiredSignatureError", "ImmatureSignatureError", "InvalidIssuedAtError",
        }:
            failure_category = "token_time_invalid"
        elif failure_type in {
            "MalformedError", "DecodeError", "InvalidSignatureError", "InvalidAlgorithmError",
            "InvalidKeyError", "PyJWKClientError",
        } or any(word in failure_detail for word in ("signature", "certificate", "algorithm", "key id")):
            failure_category = "token_signature_or_format_invalid"
        else:
            failure_category = "token_verifier_rejected"
        logger.warning(
            "Google ID token verification failed (type %s, category %s).",
            failure_type,
            failure_category,
        )
        if failure_type in {"TransportError", "ConnectionError", "Timeout", "ReadTimeout", "ConnectTimeout"}:
            raise ValueError(
                "Apex Hub could not reach Google's verification service. Check the backend's outbound HTTPS "
                "connection and try again."
            ) from None
        if failure_category == "audience_mismatch" or failure_type == "InvalidAudienceError":
            logger.error("Google ID token audience did not match the configured Web client.")
            raise ValueError(
                "Google issued a token for a different OAuth client. Confirm the browser's configured client ID "
                "matches the backend's GOOGLE_CLIENT_ID, rebuild the frontend, restart Django, and retry."
            ) from None
        if failure_category == "issuer_mismatch":
            logger.error("Google ID token issuer was not accepted by the verifier.")
            raise ValueError("Google's identity token issuer could not be validated. Retry, then contact support if it persists.") from None
        if failure_category == "token_time_invalid":
            if "expired" in failure_detail or failure_type == "ExpiredSignatureError":
                raise ValueError("Google's identity token appears expired even after the allowed clock tolerance. Retry immediately; if it repeats, verify the backend's UTC clock and NTP synchronization.") from None
            raise ValueError("Google's identity token was issued ahead of the backend clock beyond the allowed tolerance. Verify the backend's UTC clock and NTP synchronization, then retry.") from None
        if failure_category == "token_signature_or_format_invalid":
            raise ValueError("Google's identity token signature or format could not be validated. Retry once; if it persists, check backend access to Google's signing certificates.") from None
        if failure_type == "ImportError":
            logger.error("Google ID token verification dependency is unavailable in this backend environment.")
            raise ValueError("Google sign-in verification is unavailable on this server. Contact the Apex Hub administrator.") from None
        logger.error("Google ID token was rejected by the verifier (safe category %s).", failure_category)
        raise ValueError(
            f"Apex Hub could not validate Google's identity token (diagnostic: {failure_category}). "
            "Retry once; if it persists, ask the administrator to check the backend log for this category."
        ) from None

    issuer = claims.get("iss")
    audience = claims.get("aud")
    valid_audience = audience == client_id or (isinstance(audience, list) and client_id in audience)
    if not valid_audience:
        logger.warning("Google ID token audience did not match the configured Web client.")
        raise ValueError(
            "This Google sign-in was issued for a different OAuth client. Ensure the frontend and backend "
            "client IDs are the same Web application client, then rebuild the frontend and restart the backend."
        )
    if issuer not in {"accounts.google.com", "https://accounts.google.com"}:
        logger.warning("Google ID token issuer was not accepted.")
        raise ValueError("Google returned an identity token from an unrecognized issuer. Please try again.")

    subject = claims.get("sub")
    email = str(claims.get("email", "")).strip().lower()
    verified_email = claims.get("email_verified") is True or str(claims.get("email_verified", "")).lower() == "true"
    if (
        not isinstance(subject, str) or not subject or len(subject) > 255
        or not email or len(email) > 254 or not verified_email
    ):
        logger.warning("Google ID token was missing a subject or verified email claim.")
        raise ValueError("Google did not provide a verified email for this sign-in. Verify the Google account and retry.")
    return {"sub": subject, "email": email, "claims": claims}


def exchange_google_auth_code(code: str, state: str, request, *, expected_intent: str) -> dict:
    """Exchange a GIS popup authorization code server-side and verify its ID token."""
    client_id = getattr(settings, "GOOGLE_CLIENT_ID", "").strip()
    client_secret = getattr(settings, "GOOGLE_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        logger.error("Google code exchange is unavailable because OAuth credentials are not configured.")
        raise ValueError("Google sign-in is not configured. Contact your Apex Hub administrator.")
    if not isinstance(code, str) or not code or len(code) > 4096:
        logger.warning("Google code exchange rejected (missing_or_invalid_authorization_code).")
        raise ValueError("Google did not return a usable one-time sign-in code. Refresh the page and try again.")
    if not isinstance(state, str) or not state or len(state) > 256:
        raise ValueError("This Google sign-in request has expired. Please try again.")
    if request.headers.get("X-Requested-With") != "XMLHttpRequest":
        logger.warning("Google code exchange rejected because the required X-Requested-With header was missing.")
        raise ValueError("Apex Hub did not receive the required sign-in request header. Refresh and retry; if it repeats, check that the proxy forwards X-Requested-With.")

    origin = request.headers.get("Origin", "").rstrip("/")
    allowed_origins = {origin_value.rstrip("/") for origin_value in getattr(settings, "CORS_ALLOWED_ORIGINS", [])}
    public_app_url = getattr(settings, "PUBLIC_APP_URL", "").strip().rstrip("/")
    if public_app_url:
        allowed_origins.add(public_app_url)
    if not origin or origin not in allowed_origins:
        raise ValueError("Google could not verify this sign-in. Please refresh and try again.")
    if not _consume_nonce(state, expected_intent):
        raise ValueError("This Google sign-in request has expired. Please try again.")

    try:
        response = requests.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uri": origin,
                "grant_type": "authorization_code",
            },
            timeout=10,
        )
        if response.status_code != 200:
            try:
                provider_error = response.json().get("error", "unknown")
            except (AttributeError, ValueError):
                provider_error = "unknown"
            if provider_error not in {
                "invalid_grant", "invalid_client", "unauthorized_client", "redirect_uri_mismatch",
                "invalid_request", "unsupported_grant_type", "access_denied", "temporarily_unavailable",
                "server_error", "unknown",
            }:
                provider_error = "other"
            logger.warning(
                "Google authorization code exchange was rejected (HTTP %s, provider error %s).",
                response.status_code,
                provider_error,
            )
            # Keep Google's detailed error_description private: it can contain request
            # data. Return a small, actionable set of safe configuration hints instead
            # of masking every failure with the same generic message.
            if provider_error == "redirect_uri_mismatch":
                raise ValueError(
                    "Google rejected the callback origin. Add the exact address shown in your browser "
                    "(including http or https and port, with no path) to this OAuth client's Authorized "
                    "redirect URIs, then restart the sign-in."
                )
            if provider_error in {"invalid_client", "unauthorized_client"}:
                logger.error(
                    "Google rejected the configured OAuth client credentials (%s). "
                    "Confirm the deployed client ID and secret belong to the same Web application client, "
                    "then restart the backend.",
                    provider_error,
                )
                raise ValueError(
                    "Google rejected Apex Hub's server credentials. The administrator must check that "
                    "the deployed Google client ID and secret belong to the same Web application client, "
                    "then restart the backend."
                )
            if provider_error == "invalid_grant":
                raise ValueError(
                    "Google rejected this one-time sign-in code. It may have expired or already been used; "
                    "refresh the page and try again. If this repeats, ask the administrator to verify that "
                    "the Authorized redirect URI exactly matches the browser origin."
                )
            if provider_error in {"access_denied", "temporarily_unavailable", "server_error"}:
                raise ValueError("Google did not complete this sign-in. Retry, and confirm the account is allowed by the OAuth consent-screen settings.")
            logger.error("Google rejected the authorization-code exchange (provider error %s).", provider_error)
            raise ValueError("Google rejected the sign-in exchange. Ask the administrator to check the backend log for the provider error code.")
        try:
            token_response = response.json()
        except (AttributeError, ValueError):
            logger.error("Google token endpoint returned an unreadable success response.")
            raise ValueError("Google returned an unreadable sign-in response. Please retry; if it repeats, contact support.") from None
        id_token = token_response.get("id_token") if isinstance(token_response, dict) else None
        if not id_token:
            logger.error("Google token exchange succeeded without an ID token; verify the openid scope and OAuth client configuration.")
            raise ValueError("Google completed the exchange without an identity token. Confirm the sign-in requests the openid scope and retry.")
        return _verified_google_claims(id_token)
    except ValueError:
        raise
    except Exception as exc:
        failure_type = type(exc).__name__
        logger.warning("Google authorization code exchange failed (%s).", failure_type)
        if failure_type in {"ConnectionError", "Timeout", "ReadTimeout", "ConnectTimeout"}:
            raise ValueError("Apex Hub could not reach Google's sign-in service. Check the backend's outbound HTTPS connection and try again.") from None
        raise ValueError("Apex Hub could not complete Google's sign-in exchange. Ask the administrator to check the backend log for the safe failure type.") from None


def _record_failed_login(request, email: str, reason: str) -> None:
    LoginHistory.objects.create(
        email=email or "",
        success=False,
        ip_address=get_client_ip(request),
        user_agent=request.META.get("HTTP_USER_AGENT", "")[:1000],
        failure_reason=reason[:255],
    )


def _issue_apex_session(user: User, request) -> dict:
    """Issue the same JWT claims and user payload as the existing password flow."""
    if not user.is_active:
        raise ValueError("This Apex Hub account is inactive. Contact your school administrator.")
    if getattr(settings, "MAINTENANCE_MODE", False) and user.role != UserRole.SUPER_ADMIN:
        raise ValueError("Apex Hub is currently under maintenance. Please try again later.")

    user.last_login_at = timezone.now()
    user.last_login_ip = get_client_ip(request)
    user.save(update_fields=["last_login_at", "last_login_ip", "updated_at"])

    try:
        from apps.accounts.dual_roles import ensure_primary_assignment, role_payload, switch_role

        ensure_primary_assignment(user)
        dual = role_payload(user)
        primary = dual.get("primary_role")
        if primary and normalize_role(user.role) != primary and primary in dual.get("available_roles", []):
            user = switch_role(user=user, role=primary)
    except Exception:
        logger.exception("Could not restore a user's primary role after Google authentication.")

    refresh = CustomTokenObtainPairSerializer.get_token(user)
    LoginHistory.objects.create(
        user=user,
        email=user.email,
        success=True,
        ip_address=user.last_login_ip,
        user_agent=request.META.get("HTTP_USER_AGENT", "")[:1000],
    )
    return {
        "success": True,
        "refresh": str(refresh),
        "access": str(refresh.access_token),
        "user": UserSerializer(user, context={"request": request}).data,
    }


class GoogleNonceView(APIView):
    """Short-lived nonce used by Google Identity Services for sign-in."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "google_nonce"
    authentication_classes = []

    def get(self, request):
        if not getattr(settings, "GOOGLE_CLIENT_ID", "").strip() or not getattr(settings, "GOOGLE_CLIENT_SECRET", "").strip():
            logger.error("Google sign-in is unavailable because GOOGLE_CLIENT_ID is not configured.")
            return Response({"success": False, "message": "Google sign-in is not configured."}, status=503)
        try:
            return Response({"success": True, "data": {"nonce": _new_nonce("signin")}})
        except Exception:
            logger.exception("Could not create a Google sign-in nonce.")
            return Response({"success": False, "message": "Google sign-in is temporarily unavailable."}, status=503)


class GoogleLinkNonceView(APIView):
    permission_classes = [IsAuthenticated, TenantActivePermission]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "google_nonce"

    def get(self, request):
        if not getattr(settings, "GOOGLE_CLIENT_ID", "").strip() or not getattr(settings, "GOOGLE_CLIENT_SECRET", "").strip():
            logger.error("Google account linking is unavailable because GOOGLE_CLIENT_ID is not configured.")
            return Response({"success": False, "message": "Google sign-in is not configured."}, status=503)
        try:
            return Response({"success": True, "data": {"nonce": _new_nonce("link")}})
        except Exception:
            logger.exception("Could not create a Google account-link nonce.")
            return Response({"success": False, "message": "Google account linking is temporarily unavailable."}, status=503)


class GoogleSignInView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "google_login"

    def post(self, request):
        try:
            identity = exchange_google_auth_code(
                request.data.get("code"), request.data.get("state"), request, expected_intent="signin",
            )
        except ValueError as exc:
            return Response({"success": False, "message": str(exc)}, status=status.HTTP_401_UNAUTHORIZED)
        except Exception:
            logger.exception("Unexpected Google sign-in failure.")
            return Response({"success": False, "message": "Google sign-in could not be completed."}, status=500)

        linked = GoogleIdentity.objects.select_related("user").filter(
            provider="google", provider_user_id=identity["sub"],
        ).first()
        if not linked:
            _record_failed_login(request, identity["email"], "Google identity is not linked to an Apex Hub account")
            return Response({"success": False, "message": UNLINKED_ACCOUNT_MESSAGE}, status=status.HTTP_403_FORBIDDEN)

        try:
            data = _issue_apex_session(linked.user, request)
        except ValueError as exc:
            _record_failed_login(request, linked.user.email, "Google sign-in rejected by Apex Hub account policy")
            return Response({"success": False, "message": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        return Response(data)


class GoogleIdentityStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        identity = GoogleIdentity.objects.filter(user=request.user, provider="google").first()
        return Response({"success": True, "data": {
            "linked": bool(identity),
            "email": identity.email_at_linking if identity else "",
        }})


class GoogleLinkView(APIView):
    permission_classes = [IsAuthenticated, TenantActivePermission]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "google_link"

    @transaction.atomic
    def post(self, request):
        try:
            identity = exchange_google_auth_code(
                request.data.get("code"), request.data.get("state"), request, expected_intent="link",
            )
        except ValueError as exc:
            return Response({"success": False, "message": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception:
            logger.exception("Unexpected Google account-link failure.")
            return Response({"success": False, "message": "Google account linking could not be completed."}, status=500)

        user = User.objects.select_for_update().get(pk=request.user.pk)
        if not user.is_active:
            return Response({"success": False, "message": "This Apex Hub account is inactive."}, status=403)
        if identity["email"] != user.email.strip().lower():
            return Response({
                "success": False,
                "message": "Use a verified Google account with the same email address as your Apex Hub account.",
            }, status=400)

        linked_subject = GoogleIdentity.objects.filter(provider="google", provider_user_id=identity["sub"]).first()
        if linked_subject and linked_subject.user_id != user.id:
            return Response({"success": False, "message": "This Google account is already linked to another Apex Hub account."}, status=409)
        existing = GoogleIdentity.objects.filter(user=user, provider="google").first()
        if existing and existing.provider_user_id != identity["sub"]:
            return Response({"success": False, "message": "A different Google account is already linked. Contact support to change it."}, status=409)
        if existing:
            existing.email_at_linking = identity["email"]
            existing.save(update_fields=["email_at_linking", "updated_at"])
            return Response({"success": True, "message": "Google sign-in is already linked to this account."})

        try:
            with transaction.atomic():
                GoogleIdentity.objects.create(
                    user=user,
                    provider="google",
                    provider_user_id=identity["sub"],
                    email_at_linking=identity["email"],
                )
        except IntegrityError:
            return Response({"success": False, "message": "This Google account could not be linked. Refresh and try again."}, status=409)
        return Response({"success": True, "message": "Google sign-in linked to your Apex Hub account."}, status=201)
