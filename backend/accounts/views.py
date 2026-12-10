import secrets

import structlog
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import transaction
from django.middleware.csrf import get_token
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.throttling import BaseThrottle, ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.authentication import enforce_cookie_csrf, get_token_session
from accounts.models import TelegramChat, UserProfile, UserSession
from accounts.serializers import (
    LoginSerializer,
    LogoutSerializer,
    RegisterSerializer,
    RevokeSessionSerializer,
    UserProfileSerializer,
    UserSessionSerializer,
    VerifyOTPSerializer,
)
from common.telegram import send_telegram_otp

User = get_user_model()
logger = structlog.get_logger(__name__)


class CsrfTokenView(APIView):
    authentication_classes = ()
    permission_classes = (permissions.AllowAny,)
    throttle_classes = ()  # asked for on every page load; it must not use up the per-IP login limit

    def get(self, request):
        response = Response({"csrfToken": get_token(request)})
        response["Cache-Control"] = "no-store"
        return response


def get_telegram_chat_id(telegram_handle: str) -> str:
    """
    Looks up the numeric chat ID for a given Telegram handle.
    First clean the handle (lowercase, strip whitespace, strip '@').
    """
    if not telegram_handle:
        return None
    clean_handle = telegram_handle.lower().strip().lstrip("@")
    # 1. Lookup in TelegramChat mapping table
    chat_mapping = TelegramChat.objects.filter(username=clean_handle).first()
    if chat_mapping:
        return chat_mapping.chat_id
    # 2. Look up in UserProfile
    profile = UserProfile.objects.filter(telegram_handle__iexact=clean_handle).first()
    if profile and profile.telegram_chat_id:
        return profile.telegram_chat_id
    return None


class RegisterView(APIView):
    authentication_classes = ()
    permission_classes = (permissions.AllowAny,)
    throttle_scope = "auth"

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        validated_data = serializer.validated_data
        first_name = validated_data["first_name"]
        last_name = validated_data["last_name"]
        telegram_handle = validated_data["telegram_handle"]

        # Validate chat_id BEFORE creating user to prevent orphan records
        chat_id = get_telegram_chat_id(telegram_handle)
        if not chat_id:
            return Response(
                {"error": "Telegram botimiz orqali ro'yxatdan o'tish uchun avval botga kirib /start tugmasini bosing."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Generate a 6-digit verification code (cryptographically secure)
        otp_code = f"{secrets.randbelow(900000) + 100000}"
        otp_expiry = timezone.now() + timezone.timedelta(minutes=5)

        with transaction.atomic():
            # Create user (inactive until OTP verified)
            user = User.objects.create(
                username=telegram_handle.lower(),
                email=f"{telegram_handle.lower()}@esindami.local",
                first_name=first_name,
                last_name=last_name,
                is_active=False,
            )
            user.set_unusable_password()
            user.save()

            # Create UserProfile
            UserProfile.objects.create(
                user=user,
                telegram_handle=telegram_handle,
                telegram_chat_id=chat_id,
                otp_code=otp_code,
                otp_expiry=otp_expiry,
            )

        # Use telegram_chat_id for OTP delivery
        dispatch_success = send_telegram_otp(chat_id, otp_code, telegram_handle)

        logger.info(
            "Foydalanuvchi ro'yxatdan o'tdi, tasdiqlash kodi yuborildi",
            username=telegram_handle.lower(),
            telegram=telegram_handle,
        )

        return Response(
            {
                "message": "Tasdiqlash kodi Telegram orqali yuborildi.",
                "telegram_handle": telegram_handle,
                "telegram_dispatch": "sent" if dispatch_success else "failed",
            },
            status=status.HTTP_201_CREATED,
        )


class VerifyOTPView(APIView):
    authentication_classes = ()
    permission_classes = (permissions.AllowAny,)
    throttle_scope = "auth"

    @transaction.atomic
    def post(self, request):
        if "Origin" in request.headers or "Sec-Fetch-Site" in request.headers:
            enforce_cookie_csrf(request)
        serializer = VerifyOTPSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        handle = serializer.validated_data["telegram_handle"]
        otp_code = serializer.validated_data["otp_code"]
        ip_address = BaseThrottle().get_ident(request)
        ip_key = f"otp_ip_attempts:{ip_address}"
        if cache.get(ip_key, 0) >= 10:
            return Response(
                {"error": "Juda ko'p urinish. Keyinroq urinib ko'ring."}, status=status.HTTP_429_TOO_MANY_REQUESTS
            )

        profiles = UserProfile.objects.select_for_update()
        profile = profiles.filter(telegram_handle__iexact=handle).first()
        if profile is None:
            profile = profiles.filter(telegram_handle__iexact=f"@{handle}").first()
        if not profile or not profile.otp_code or not profile.otp_expiry or profile.otp_expiry <= timezone.now():
            return self.invalid_code(ip_key)

        if not secrets.compare_digest(profile.otp_code, otp_code):
            profile.otp_attempts += 1
            if profile.otp_attempts >= 5:
                profile.otp_code = None
                profile.otp_expiry = None
            profile.save(update_fields=["otp_attempts", "otp_code", "otp_expiry"])
            return self.invalid_code(ip_key)

        profile.otp_code = None
        profile.otp_expiry = None
        profile.otp_attempts = 0
        profile.save(update_fields=["otp_code", "otp_expiry", "otp_attempts"])
        return login_response(request, profile, ip_address)

    @staticmethod
    def invalid_code(ip_key):
        return count_failed_attempt(ip_key)


LINK_EXPIRED = "Login havolasi eskirgan yoki ishlatilgan. Botdan yangisini oling."


def count_failed_attempt(ip_key, message="Tasdiqlash kodi noto'g'ri yoki muddati o'tgan."):
    if not cache.add(ip_key, 1, timeout=300):
        try:
            cache.incr(ip_key)
        except ValueError:
            cache.add(ip_key, 1, timeout=300)
    return Response({"error": message}, status=status.HTTP_400_BAD_REQUEST)


def login_response(request, profile, ip_address):
    """Activate the user, open a session and set the auth cookies (code login and one-click login)."""
    user = profile.user
    if not user.is_active:
        user.is_active = True
        user.save(update_fields=["is_active"])

    # Generate JWT Tokens
    refresh = RefreshToken.for_user(user)

    user_agent = request.META.get("HTTP_USER_AGENT", "")

    session = UserSession.objects.create(
        user=user, refresh_token_id=refresh.payload["jti"], ip_address=ip_address, user_agent=user_agent
    )
    refresh["session_id"] = str(session.id)

    logger.info("Foydalanuvchi muvaffaqiyatli kirish qildi", username=user.username)

    response = Response(
        {
            "message": "Ro'yxatdan o'tish muvaffaqiyatli yakunlandi.",
            "refresh": str(refresh),
            "access": str(refresh.access_token),
            "user": {
                "id": str(user.id),
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "telegram_handle": profile.telegram_handle,
            },
        },
        status=status.HTTP_200_OK,
    )

    # Set HTTP-Only, Secure, Lax cookies
    response.set_cookie(
        key="access_token",
        value=str(refresh.access_token),
        httponly=True,
        secure=settings.SESSION_COOKIE_SECURE,
        samesite="Lax",
        max_age=3600 * 24,  # 1 day
    )
    response.set_cookie(
        key="refresh_token",
        value=str(refresh),
        httponly=True,
        secure=settings.SESSION_COOKIE_SECURE,
        samesite="Lax",
        max_age=3600 * 24 * 7,  # 7 days
    )
    return response


class TelegramLinkLoginView(APIView):
    """One-click login from the bot's button. POST only: Telegram's link preview sends GET requests."""

    authentication_classes = ()
    permission_classes = (permissions.AllowAny,)
    throttle_scope = "auth"

    @transaction.atomic
    def post(self, request):
        if "Origin" in request.headers or "Sec-Fetch-Site" in request.headers:
            enforce_cookie_csrf(request)
        ip_address = BaseThrottle().get_ident(request)
        ip_key = f"otp_ip_attempts:{ip_address}"
        if cache.get(ip_key, 0) >= 10:
            return Response(
                {"error": "Juda ko'p urinish. Keyinroq urinib ko'ring."}, status=status.HTTP_429_TOO_MANY_REQUESTS
            )

        token = request.data.get("token")
        if not isinstance(token, str) or not 20 <= len(token) <= 100:
            return count_failed_attempt(ip_key, LINK_EXPIRED)
        profile = (
            UserProfile.objects.select_for_update()
            .filter(login_token_hash=UserProfile.hash_login_token(token), login_token_expiry__gt=timezone.now())
            .first()
        )
        if profile is None:
            return count_failed_attempt(ip_key, LINK_EXPIRED)

        # Single use: the link and the code sent with it both stop working.
        profile.login_token_hash = None
        profile.login_token_expiry = None
        profile.otp_code = None
        profile.otp_expiry = None
        profile.otp_attempts = 0
        profile.save(update_fields=["login_token_hash", "login_token_expiry", "otp_code", "otp_expiry", "otp_attempts"])
        return login_response(request, profile, ip_address)


class LoginRequestView(APIView):
    authentication_classes = ()
    permission_classes = (permissions.AllowAny,)
    throttle_scope = "auth"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        telegram_handle = serializer.validated_data["telegram_handle"]

        try:
            user = User.objects.filter(username=telegram_handle.lower()).first()
            if not user:
                profile = UserProfile.objects.filter(telegram_handle__iexact=telegram_handle).first()
                if profile:
                    user = profile.user
            if not user:
                raise User.DoesNotExist()
            profile = user.profile
        except (User.DoesNotExist, UserProfile.DoesNotExist):
            return Response({"error": "Foydalanuvchi topilmadi."}, status=status.HTTP_404_NOT_FOUND)

        # Generate a 6-digit verification code
        otp_code = f"{secrets.randbelow(900000) + 100000}"
        otp_expiry = timezone.now() + timezone.timedelta(minutes=5)

        # Update profile with OTP
        profile.otp_code = otp_code
        profile.otp_expiry = otp_expiry
        profile.otp_attempts = 0
        profile.save(update_fields=["otp_code", "otp_expiry", "otp_attempts"])

        # Ensure chat_id is linked
        chat_id = profile.telegram_chat_id
        if not chat_id:
            chat_id = get_telegram_chat_id(telegram_handle)
            if chat_id:
                profile.telegram_chat_id = chat_id
                profile.save(update_fields=["telegram_chat_id"])

        if not chat_id:
            return Response(
                {"error": "Telegram botimiz orqali kirish uchun avval botga kirib /start tugmasini bosing."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        dispatch_success = send_telegram_otp(chat_id, otp_code, profile.telegram_handle)
        if not dispatch_success:
            UserProfile.objects.filter(pk=profile.pk, otp_code=otp_code, otp_expiry=otp_expiry).update(
                otp_code=None, otp_expiry=None
            )
            logger.warning("telegram_login_code_delivery_failed", user_id=str(user.pk))
            return Response(
                {"error": "Telegram kodini yuborib bo'lmadi. Botni oching va qayta urinib ko'ring."},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        logger.info("telegram_login_code_sent", user_id=str(user.pk))

        return Response(
            {
                "message": "Tasdiqlash kodi Telegram orqali yuborildi.",
                "telegram_handle": telegram_handle,
                "telegram_dispatch": "sent",
            },
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @transaction.atomic
    def post(self, request):
        session = get_token_session(request.auth, UserSession.objects.select_for_update())
        if "refresh" in request.data:
            serializer = LogoutSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            token = RefreshToken(serializer.validated_data["refresh"])
            if token.get("session_id") != str(session.pk):
                return Response({"refresh": "Token ushbu sessiyaga tegishli emas."}, status=status.HTTP_400_BAD_REQUEST)
            token.blacklist()

        revoke_session(session)
        logger.info("Foydalanuvchi tizimdan chiqdi", username=request.user.username)
        response = Response({"message": "Muvaffaqiyatli chiqildi."}, status=status.HTTP_200_OK)

        # Clear cookies on logout
        response.delete_cookie("access_token")
        response.delete_cookie("refresh_token")
        return response


class RefreshSessionThrottle(ScopedRateThrottle):
    """Count refreshes per session: a per-IP count logged out everyone behind a shared IP (mobile carriers, offices)."""

    def get_cache_key(self, request, _view):
        raw = request.data.get("refresh") or request.COOKIES.get("refresh_token")
        try:
            session_id = RefreshToken(raw).get("session_id") if isinstance(raw, str) and raw else None
        except TokenError:
            session_id = None
        # No valid token: the view answers 401 without writing anything, so there is nothing to limit.
        return self.cache_format % {"scope": self.scope, "ident": session_id} if session_id else None


class CookieTokenRefreshView(APIView):
    permission_classes = (permissions.AllowAny,)

    authentication_classes = ()
    throttle_classes = (RefreshSessionThrottle,)
    throttle_scope = "refresh"

    def get_authenticate_header(self, _request):
        return 'Bearer realm="api"'

    @transaction.atomic
    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            refresh_token = request.COOKIES.get("refresh_token")
            if refresh_token:
                enforce_cookie_csrf(request)
        serializer = TokenRefreshSerializer(data={"refresh": refresh_token})
        try:
            refresh = RefreshToken(refresh_token) if isinstance(refresh_token, str) and refresh_token else None
            if refresh is None:
                raise TokenError("Refresh token is required")
            session = get_token_session(refresh, UserSession.objects.select_for_update())
            serializer.is_valid(raise_exception=True)
        except TokenError as exc:
            raise InvalidToken(str(exc)) from exc

        res_data = serializer.validated_data
        if "refresh" in res_data:
            session.refresh_token_id = RefreshToken(res_data["refresh"])["jti"]
            session.save(update_fields=["refresh_token_id", "last_activity"])
        response = Response(res_data, status=status.HTTP_200_OK)

        access_token = res_data.get("access")
        if access_token:
            response.set_cookie(
                key="access_token",
                value=access_token,
                httponly=True,
                secure=settings.SESSION_COOKIE_SECURE,
                samesite="Lax",
                max_age=3600 * 24,  # 1 day
            )

        new_refresh = res_data.get("refresh")
        if new_refresh:
            response.set_cookie(
                key="refresh_token",
                value=new_refresh,
                httponly=True,
                secure=settings.SESSION_COOKIE_SECURE,
                samesite="Lax",
                max_age=3600 * 24 * 7,  # 7 days
            )

        return response


class UserProfileView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @staticmethod
    def _build_profile_response(user):
        return {
            "id": str(user.id),
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "telegram_handle": user.profile.telegram_handle,
            "telegram_chat_id": user.profile.telegram_chat_id,
            "timezone": user.profile.timezone,
            "telegram_notifications": user.profile.telegram_notifications,
            "in_app_notifications": user.profile.in_app_notifications,
            "browser_notifications": user.profile.browser_notifications,
        }

    def get(self, request):
        return Response(self._build_profile_response(request.user), status=status.HTTP_200_OK)

    def patch(self, request):
        user = request.user
        serializer = UserProfileSerializer(instance=user, data=request.data, context={"request": request}, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        serializer.save()
        user.refresh_from_db()
        return Response(self._build_profile_response(user), status=status.HTTP_200_OK)


class UserSessionListView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        sessions = UserSession.objects.filter(user=request.user, is_active=True)
        serializer = UserSessionSerializer(sessions, many=True, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)


class UserSessionRevokeView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @transaction.atomic
    def post(self, request):
        serializer = RevokeSessionSerializer(data=request.data, context={"request": request})
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        session_id = serializer.validated_data["session_id"]
        session = UserSession.objects.select_for_update().get(id=session_id, user=request.user)

        revoke_session(session)

        logger.info("Sessiya bekor qilindi", user=request.user.email, session_id=str(session_id))
        return Response({"message": "Sessiya muvaffaqiyatli yakunlandi."}, status=status.HTTP_200_OK)


def revoke_session(session):
    session.is_active = False
    session.save(update_fields=["is_active"])
    outstanding = OutstandingToken.objects.filter(jti=session.refresh_token_id, user_id=session.user_id).first()
    if outstanding:
        BlacklistedToken.objects.get_or_create(token=outstanding)


class FrontendLogView(APIView):
    permission_classes = (permissions.IsAuthenticated,)
    throttle_scope = "user"

    def post(self, request):
        level = request.data.get("level", "info").lower()
        message = request.data.get("message", "")
        stack = request.data.get("stack", "")
        url = request.data.get("url", "")

        frontend_logger = structlog.get_logger("frontend")
        log_payload = {"frontend_url": url, "stack_trace": stack, "client_ip": request.META.get("REMOTE_ADDR")}

        if level == "error":
            frontend_logger.error(message, **log_payload)
        elif level == "warning":
            frontend_logger.warning(message, **log_payload)
        else:
            frontend_logger.info(message, **log_payload)

        return Response({"status": "logged"}, status=status.HTTP_200_OK)
