"""Account views."""
from __future__ import annotations

from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.accounts.models import LoginHistory, User, UserDevice
from apps.accounts.permissions import CanManageUsers, CanViewOwnProfile
from apps.accounts.serializers import (
    ChangePasswordSerializer,
    CustomTokenObtainPairSerializer,
    CustomTokenRefreshSerializer,
    LoginHistorySerializer,
    PasswordResetConfirmSerializer,
    PasswordResetCompleteSerializer,
    PasswordResetRequestSerializer,
    PasswordResetVerifySerializer,
    UserCreateSerializer,
    UserDeviceSerializer,
    UserSerializer,
    UserUpdateSerializer,
)
from apps.core.constants import UserRole, normalize_role
from apps.core.exports import pdf_attachment_response
from apps.core.mixins import get_client_ip
from apps.core.permissions import TenantActivePermission
from apps.core.pdf_template import build_headed_paper_pdf


class LoginThrottle(AnonRateThrottle):
    scope = "login"


class PasswordResetThrottle(AnonRateThrottle):
    scope = "password_reset"


class CustomTokenObtainPairView(TokenObtainPairView):
    """Login must ignore any stale Bearer token sent by the client."""
    serializer_class = CustomTokenObtainPairSerializer
    throttle_classes = [LoginThrottle]
    authentication_classes = ()


class CustomTokenRefreshView(TokenRefreshView):
    serializer_class = CustomTokenRefreshSerializer


class LogoutView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        try:
            refresh_token = request.data.get("refresh")
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
        except Exception:
            pass
        return Response({"success": True, "message": "Logged out successfully."})


class PasswordResetRequestView(generics.GenericAPIView):
    serializer_class = PasswordResetRequestSerializer
    permission_classes = [AllowAny]
    throttle_classes = [PasswordResetThrottle]

    def post(self, request: Request) -> Response:
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        result = ser.save()
        return Response({
            "success": True,
            "message": (
                f"A 6-digit verification code has been sent to {result['email']}. "
                f"It expires in {result['expires_in_minutes']} minutes."
            ),
            "data": result,
        })


class PasswordResetConfirmView(generics.GenericAPIView):
    serializer_class = PasswordResetConfirmSerializer
    permission_classes = [AllowAny]
    throttle_classes = [PasswordResetThrottle]

    def post(self, request: Request) -> Response:
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response({
            "success": True,
            "message": "Your password has been reset. You can sign in with your new password.",
        })


class PasswordResetVerifyView(generics.GenericAPIView):
    serializer_class = PasswordResetVerifySerializer
    permission_classes = [AllowAny]
    throttle_classes = [PasswordResetThrottle]

    def post(self, request: Request) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        grant = serializer.save()
        return Response({
            "success": True,
            "message": "Your email is verified. Create a new password to finish resetting your account.",
            "data": grant,
        })


class PasswordResetCompleteView(generics.GenericAPIView):
    serializer_class = PasswordResetCompleteSerializer
    permission_classes = [AllowAny]
    throttle_classes = [PasswordResetThrottle]

    def post(self, request: Request) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({
            "success": True,
            "message": "Your password has been reset. You can sign in with your new password.",
        })


class MeAvatarView(APIView):
    """Upload or remove the authenticated user's profile picture."""

    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.request.method == "DELETE":
            return [IsAuthenticated()]
        return [IsAuthenticated(), TenantActivePermission()]

    def post(self, request: Request) -> Response:
        from apps.accounts.avatar_service import upload_user_avatar
        from apps.accounts.profile_serializers import MeProfileSerializer

        uploaded = request.FILES.get("avatar") or request.FILES.get("image")
        if not uploaded:
            return Response(
                {"success": False, "error": {"message": "No image file provided. Use field name 'avatar'."}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            upload_user_avatar(request.user, uploaded)
        except ValueError as exc:
            return Response(
                {"success": False, "error": {"message": str(exc)}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = (
            User.objects.select_related("staff_profile", "parent_profile", "tenant", "profile_picture")
            .filter(pk=request.user.pk)
            .first()
            or request.user
        )
        data = MeProfileSerializer(user, context={"request": request}).data
        return Response({
            "success": True,
            "message": "Profile picture uploaded successfully.",
            "data": data,
        })

    def delete(self, request: Request) -> Response:
        from apps.accounts.avatar_service import delete_user_avatar
        from apps.accounts.profile_serializers import MeProfileSerializer

        delete_user_avatar(request.user)
        user = (
            User.objects.select_related("staff_profile", "parent_profile", "tenant", "profile_picture")
            .filter(pk=request.user.pk)
            .first()
            or request.user
        )
        data = MeProfileSerializer(user, context={"request": request}).data
        return Response({
            "success": True,
            "message": "Profile picture removed.",
            "data": data,
        })


class MeView(generics.RetrieveUpdateAPIView):
    """Personal profile — self-service fields only; critical data is admin-managed."""

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsAuthenticated()]
        return [IsAuthenticated(), TenantActivePermission()]

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            from apps.accounts.profile_serializers import MeProfileUpdateSerializer
            return MeProfileUpdateSerializer
        from apps.accounts.profile_serializers import MeProfileSerializer
        return MeProfileSerializer

    def get_object(self) -> User:
        user = self.request.user
        return (
            User.objects.select_related("staff_profile", "parent_profile", "tenant")
            .filter(pk=user.pk)
            .first()
            or user
        )

    def retrieve(self, request: Request, *args, **kwargs) -> Response:
        serializer = self.get_serializer(self.get_object())
        return Response({"success": True, "data": serializer.data})

    def update(self, request: Request, *args, **kwargs) -> Response:
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        output = self.get_serializer(instance)
        return Response({
            "success": True,
            "message": "Profile updated successfully.",
            "data": output.data,
        })


class HeadedPaperPdfView(APIView):
    """
    Blank school letterhead sheets for staff (not parents).

    Query: ?pages=N (1–50). Page 1 has the full header; all pages have the footer.
    """

    permission_classes = [IsAuthenticated, TenantActivePermission]

    def get(self, request: Request) -> Response:
        user = request.user
        role = normalize_role(getattr(user, "role", "") or getattr(user, "effective_role", ""))
        if role in {UserRole.PARENT, UserRole.STUDENT}:
            return Response(
                {
                    "success": False,
                    "message": "Headed paper is available to school staff only.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        if getattr(user, "is_super_admin", False) and not getattr(user, "tenant_id", None):
            return Response(
                {
                    "success": False,
                    "message": "Headed paper requires a school context.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        tenant = getattr(user, "tenant", None)
        if tenant is None:
            return Response(
                {"success": False, "message": "No school linked to this account."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            pages = int(request.query_params.get("pages") or 1)
        except (TypeError, ValueError):
            pages = 1
        pages = max(1, min(pages, 50))
        pdf_bytes = build_headed_paper_pdf(
            tenant=tenant,
            page_count=pages,
            request=request,
        )
        code = (getattr(tenant, "code", None) or "school").replace(" ", "-")
        return pdf_attachment_response(
            pdf_bytes=pdf_bytes,
            filename=f"{code}-headed-paper-{pages}p.pdf",
        )


class ChangePasswordView(generics.GenericAPIView):
    serializer_class = ChangePasswordSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = request.user
        user.set_password(ser.validated_data["new_password"])
        if getattr(user, "must_change_password", False):
            user.must_change_password = False
        user.save(update_fields=["password", "must_change_password", "updated_at"])
        return Response({"success": True, "message": "Password changed successfully."})


class UserViewSet(viewsets.ModelViewSet):
    permission_classes = [CanManageUsers, TenantActivePermission]
    filterset_fields = ["role", "is_active", "is_email_verified"]
    search_fields = ["email", "first_name", "last_name", "phone"]
    ordering_fields = ["last_name", "created_at"]

    def get_serializer_class(self):
        if self.action == "create":
            return UserCreateSerializer
        if self.action in ("update", "partial_update"):
            return UserUpdateSerializer
        return UserSerializer

    def get_queryset(self):
        user = self.request.user
        if user.role == UserRole.SUPER_ADMIN:
            tenant_id = self.request.query_params.get("tenant_id")
            qs = User.objects.all()
            if tenant_id:
                qs = qs.filter(tenant_id=tenant_id)
        else:
            qs = User.objects.filter(tenant=user.tenant)

        # Directory tabs: parents | staff | learners
        category = (self.request.query_params.get("category") or "").strip().lower()
        if category in ("parents", "parent"):
            qs = qs.filter(role=UserRole.PARENT)
        elif category in ("learners", "students", "student"):
            qs = qs.filter(role=UserRole.STUDENT)
        elif category in ("staff", "staffs"):
            qs = qs.filter(role__in=UserRole.STAFF_ROLES)

        return qs.select_related("tenant")

    @action(detail=True, methods=["post"])
    def verify_email(self, request: Request, pk: str = None) -> Response:
        user = self.get_object()
        user.verify_email()
        return Response({"success": True, "message": "Email verified."})

    @action(detail=True, methods=["post"])
    def deactivate(self, request: Request, pk: str = None) -> Response:
        user = self.get_object()
        user.is_active = False
        user.save(update_fields=["is_active", "updated_at"])
        return Response({"success": True, "message": "User deactivated."})


class LoginHistoryViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = LoginHistorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role == UserRole.SUPER_ADMIN:
            return LoginHistory.objects.all()
        if user.role == UserRole.SCHOOL_ADMIN:
            return LoginHistory.objects.filter(user__tenant=user.tenant)
        return LoginHistory.objects.filter(user=user)


class UserDeviceViewSet(viewsets.ModelViewSet):
    serializer_class = UserDeviceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return UserDevice.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class NotificationFeedView(APIView):
    """Role-aware navbar notification feed for all authenticated users."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        from apps.communication.services import (
            get_navbar_user_notifications,
            get_unread_user_notifications,
            get_user_notification_inbox_stats,
        )
        from apps.core.constants import TenantStatus, UserRole
        from apps.platform.services.notification_feed import get_platform_notification_summary

        user = request.user

        if user.role == UserRole.SUPER_ADMIN:
            data = get_platform_notification_summary(user)
            return Response({
                "success": True,
                "data": {
                    "unread_count": data["unread_count"],
                    "items": data["recent"],
                    "feed_type": "platform",
                    "view_all_url": "/super-admin/notifications",
                    "inbox": data.get("inbox"),
                },
            })

        from apps.communication.services import get_dismissed_feed_item_ids

        dismissed_ids = get_dismissed_feed_item_ids(user)
        items = [
            item for item in get_navbar_user_notifications(user)
            if item.get("id") not in dismissed_ids
        ]
        unread_count = get_unread_user_notifications(user)
        inbox = get_user_notification_inbox_stats(user)

        tenant = getattr(user, "tenant", None)

        if tenant:
            from apps.platform.services.plan_advertisements import get_active_plan_advertisements_for_tenant

            ad_items = get_active_plan_advertisements_for_tenant(tenant)
            if ad_items:
                existing_ids = {i.get("id") for i in items}
                pinned = [
                    ad for ad in ad_items
                    if ad.get("id") not in existing_ids and ad.get("id") not in dismissed_ids
                ]
                items = [*pinned, *items]

        if tenant and (tenant.status == TenantStatus.PENDING or not tenant.is_verified):
            pending_id = f"pending-{tenant.id}"
            if pending_id not in dismissed_ids:
                pending_item = {
                    "id": pending_id,
                    "title": "Account pending approval",
                    "message": "Your school account is awaiting super admin approval before dashboard access is granted.",
                    "type": "warning",
                    "is_read": False,
                    "priority": "high",
                    "created_at": tenant.created_at.isoformat() if tenant.created_at else "",
                    "action_url": "/school-admin",
                    "metadata": {"synthetic": True},
                }
                if not any(i.get("title") == pending_item["title"] for i in items):
                    items = [pending_item, *items]
                if not any(not i.get("is_read") for i in items):
                    unread_count = max(unread_count, 1)

        return Response({
            "success": True,
            "data": {
                "unread_count": unread_count,
                "items": items,
                "feed_type": "user",
                "view_all_url": "/school-admin/notifications",
                "inbox": inbox,
            },
        })

    def post(self, request: Request) -> Response:
        from apps.communication.services import (
            delete_all_user_notifications,
            delete_user_feed_item,
            dismiss_feed_item,
            dismiss_feed_items,
            get_dismissed_feed_item_ids,
            is_synthetic_feed_item,
            mark_all_user_notifications_read,
        )
        from apps.core.constants import TenantStatus, UserRole
        from apps.platform.services.notification_feed import (
            hide_all_platform_notifications,
            hide_platform_notification_by_id,
            mark_all_platform_notifications_read,
        )
        from apps.platform.services.plan_advertisements import get_active_plan_advertisements_for_tenant

        user = request.user
        action = request.data.get("action", "mark_all_read")
        item_id = request.data.get("item_id")

        if action == "mark_all_read":
            if user.role == UserRole.SUPER_ADMIN:
                count = mark_all_platform_notifications_read(user)
            else:
                count = mark_all_user_notifications_read(user)
            return Response({"success": True, "message": f"{count} notifications marked as read."})

        if action == "delete_one":
            if not item_id:
                return Response({"success": False, "error": {"message": "item_id is required."}}, status=400)
            if user.role == UserRole.SUPER_ADMIN:
                deleted = hide_platform_notification_by_id(user, item_id)
            else:
                deleted = delete_user_feed_item(user, item_id)
            if not deleted:
                return Response({"success": False, "error": {"message": "Notification not found."}}, status=404)
            return Response({"success": True, "message": "Notification deleted."})

        if action == "delete_all":
            if user.role == UserRole.SUPER_ADMIN:
                count = hide_all_platform_notifications(user)
            else:
                count = delete_all_user_notifications(user)
                synthetic_ids = []
                tenant = getattr(user, "tenant", None)
                if tenant:
                    synthetic_ids.extend(
                        ad["id"] for ad in get_active_plan_advertisements_for_tenant(tenant)
                    )
                    if tenant.status == TenantStatus.PENDING or not tenant.is_verified:
                        synthetic_ids.append(f"pending-{tenant.id}")
                dismissed = dismiss_feed_items(user, synthetic_ids)
                count += dismissed
            return Response({"success": True, "message": f"{count} notification(s) deleted."})

        return Response({"success": False, "error": {"message": "Unsupported action."}}, status=400)
