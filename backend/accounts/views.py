import secrets

import structlog
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import TelegramChat, UserProfile, UserSession
from accounts.serializers import (
    LoginSerializer,
    LogoutSerializer,
    PasswordResetSerializer,
    RegisterSerializer,
    RevokeSessionSerializer,
    UserProfileSerializer,
    UserSessionSerializer,
    VerifyOTPSerializer,
)
from common.telegram import send_telegram_otp

User = get_user_model()
logger = structlog.get_logger(__name__)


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
        dispatch_success = send_telegram_otp(chat_id, otp_code)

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
    permission_classes = (permissions.AllowAny,)
    throttle_scope = "auth"

    def post(self, request):
        serializer = VerifyOTPSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        telegram_handle = serializer.validated_data["telegram_handle"].strip().lower().lstrip("@")
        otp_code = serializer.validated_data["otp_code"]

        # Cache key for tracking OTP brute-force attempts
        from django.core.cache import cache
        cache_key = f"otp_attempts_{telegram_handle}"
        attempts = cache.get(cache_key, 0)

        if attempts >= 5:
            # Revoke current OTP code if attempts limit exceeded
            try:
                user = User.objects.filter(username=telegram_handle).first()
                if not user:
                    profile = UserProfile.objects.filter(telegram_handle__iexact=telegram_handle).first()
                    if profile:
                        user = profile.user
                if user:
                    profile = user.profile
                    profile.otp_code = None
                    profile.otp_expiry = None
                    profile.save()
            except Exception:
                pass
            return Response(
                {"error": "Ko'p marta xato urinish bo'lganligi sababli, xavfsizlik kodi bekor qilindi. Iltimos, yangisini so'rang."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            # Look up user by username or profile telegram_handle
            user = User.objects.filter(username=telegram_handle).first()
            if not user:
                profile = UserProfile.objects.filter(telegram_handle__iexact=telegram_handle).first()
                if profile:
                    user = profile.user
            if not user:
                raise User.DoesNotExist()
            profile = user.profile

            # Verify OTP code matches and not expired
            if profile.otp_code != otp_code:
                attempts += 1
                cache.set(cache_key, attempts, 300) # 5 minutes TTL
                
                # If this attempt hit 5, revoke the code immediately
                if attempts >= 5:
                    profile.otp_code = None
                    profile.otp_expiry = None
                    profile.save()
                    cache.delete(cache_key)
                    return Response(
                        {"error": "Ko'p marta xato urinish bo'lganligi sababli, xavfsizlik kodi bekor qilindi. Iltimos, yangisini so'rang."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                return Response(
                    {"error": f"Noto'g'ri xavfsizlik kodi. Qolgan urinishlar: {5 - attempts}"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if profile.otp_expiry < timezone.now():
                return Response(
                    {"error": "Xavfsizlik kodining amal qilish muddati tugagan."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        except (User.DoesNotExist, UserProfile.DoesNotExist):
            return Response({"error": "Foydalanuvchi topilmadi."}, status=status.HTTP_404_NOT_FOUND)

        # OTP validation matches, clear the attempts counter in cache
        cache.delete(cache_key)

        # Activate user
        user.is_active = True
        user.save()

        # Clear OTP codes in profile
        profile.otp_code = None
        profile.otp_expiry = None
        profile.save()

        # Generate JWT Tokens
        refresh = RefreshToken.for_user(user)

        # Log User Session
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            ip_address = x_forwarded_for.split(",")[0].strip()
        else:
            ip_address = request.META.get("REMOTE_ADDR")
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
        from django.conf import settings
        response.set_cookie(
            key="access_token",
            value=str(refresh.access_token),
            httponly=True,
            secure=settings.SESSION_COOKIE_SECURE,
            samesite="Lax",
            max_age=3600 * 24, # 1 day
        )
        response.set_cookie(
            key="refresh_token",
            value=str(refresh),
            httponly=True,
            secure=settings.SESSION_COOKIE_SECURE,
            samesite="Lax",
            max_age=3600 * 24 * 7, # 7 days
        )
        return response


class LoginRequestView(APIView):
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
        profile.save()

        # Ensure chat_id is linked
        chat_id = profile.telegram_chat_id
        if not chat_id:
            chat_id = get_telegram_chat_id(telegram_handle)
            if chat_id:
                profile.telegram_chat_id = chat_id
                profile.save()

        if not chat_id:
            return Response(
                {"error": "Telegram botimiz orqali kirish uchun avval botga kirib /start tugmasini bosing."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Send OTP
        dispatch_success = send_telegram_otp(chat_id, otp_code)

        # Reset OTP attempts counter for new login request
        from django.core.cache import cache
        cache.delete(f"otp_attempts_{telegram_handle.strip().lower().lstrip('@')}")

        logger.info(
            "Foydalanuvchi tizimga kirish uchun so'rov yubordi, tasdiqlash kodi yuborildi",
            username=user.username,
            telegram=profile.telegram_handle,
        )

        return Response(
            {
                "message": "Tasdiqlash kodi Telegram orqali yuborildi.",
                "telegram_handle": telegram_handle,
                "telegram_dispatch": "sent" if dispatch_success else "failed",
            },
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        # Extract refresh token from cookies first if not in request data
        data = request.data.copy()
        if "refresh" not in data or not data["refresh"]:
            refresh_token = request.COOKIES.get("refresh_token")
            if refresh_token:
                data["refresh"] = refresh_token

        serializer = LogoutSerializer(data=data)
        if not serializer.is_valid():
            response = Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            response.delete_cookie("access_token")
            response.delete_cookie("refresh_token")
            return response

        # Validate refresh token and blacklist it
        try:
            refresh_token = serializer.validated_data["refresh"]
            token = RefreshToken(refresh_token)
            jti = token.payload["jti"]
            UserSession.objects.filter(refresh_token_id=jti).update(is_active=False)
            token.blacklist()

            logger.info("Foydalanuvchi tizimdan chiqdi", username=request.user.username)
            response = Response({"message": "Muvaffaqiyatli chiqildi."}, status=status.HTTP_200_OK)
        except TokenError:
            response = Response({"error": "Xavfsizlik kodi yaroqsiz."}, status=status.HTTP_400_BAD_REQUEST)

        # Clear cookies on logout
        response.delete_cookie("access_token")
        response.delete_cookie("refresh_token")
        return response


class CookieTokenRefreshView(APIView):
    permission_classes = (permissions.AllowAny,)

    def post(self, request, *args, **kwargs):
        from rest_framework_simplejwt.views import TokenRefreshView
        from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
        from django.conf import settings

        # Extract refresh token: check request body, fallback to cookies
        refresh_token = request.data.get("refresh") or request.COOKIES.get("refresh_token")
        
        data = request.data.copy()
        if refresh_token and "refresh" not in data:
            data["refresh"] = refresh_token
            
        # Instantiate standard simplejwt TokenRefreshView's serializer
        from rest_framework_simplejwt.serializers import TokenRefreshSerializer
        serializer = TokenRefreshSerializer(data=data)
        try:
            serializer.is_valid(raise_exception=True)
        except TokenError as e:
            raise InvalidToken(e.args[0])

        res_data = serializer.validated_data
        response = Response(res_data, status=status.HTTP_200_OK)

        access_token = res_data.get("access")
        if access_token:
            response.set_cookie(
                key="access_token",
                value=access_token,
                httponly=True,
                secure=settings.SESSION_COOKIE_SECURE,
                samesite="Lax",
                max_age=3600 * 24, # 1 day
            )
        
        new_refresh = res_data.get("refresh")
        if new_refresh:
            response.set_cookie(
                key="refresh_token",
                value=new_refresh,
                httponly=True,
                secure=settings.SESSION_COOKIE_SECURE,
                samesite="Lax",
                max_age=3600 * 24 * 7, # 7 days
            )
            
        return response


class PasswordResetRequestView(APIView):
    permission_classes = (permissions.AllowAny,)

    def post(self, request):
        serializer = PasswordResetSerializer(data=request.data)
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

        # Generate a 6-digit verification code (cryptographically secure)
        otp_code = f"{secrets.randbelow(900000) + 100000}"
        otp_expiry = timezone.now() + timezone.timedelta(minutes=5)

        # Update profile with OTP
        profile.otp_code = otp_code
        profile.otp_expiry = otp_expiry
        profile.save()

        # Ensure chat_id is linked
        chat_id = profile.telegram_chat_id
        if not chat_id:
            chat_id = get_telegram_chat_id(telegram_handle)
            if chat_id:
                profile.telegram_chat_id = chat_id
                profile.save()

        if not chat_id:
            return Response(
                {"error": "Telegram botimiz orqali parolni tiklash uchun avval botga kirib /start tugmasini bosing."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Send OTP
        dispatch_success = send_telegram_otp(chat_id, otp_code)

        logger.info(
            "Foydalanuvchi parolni tiklash so'rovini yubordi, tasdiqlash kodi yuborildi",
            username=user.username,
            telegram=profile.telegram_handle,
        )

        return Response(
            {
                "message": "Tasdiqlash kodi Telegram orqali yuborildi.",
                "telegram_handle": telegram_handle,
                "telegram_dispatch": "sent" if dispatch_success else "failed",
            },
            status=status.HTTP_200_OK,
        )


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
            "email_notifications": user.profile.email_notifications,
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

    def post(self, request):
        serializer = RevokeSessionSerializer(data=request.data, context={"request": request})
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        session_id = serializer.validated_data["session_id"]
        session = UserSession.objects.get(id=session_id)

        # Mark session inactive
        session.is_active = False
        session.save()

        # Blacklist JWT token using simplejwt OutstandingToken blacklist connection
        outstanding = OutstandingToken.objects.filter(jti=session.refresh_token_id).first()
        if outstanding:
            BlacklistedToken.objects.get_or_create(token=outstanding)

        logger.info("Sessiya bekor qilindi", user=request.user.email, session_id=str(session_id))
        return Response({"message": "Sessiya muvaffaqiyatli yakunlandi."}, status=status.HTTP_200_OK)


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
