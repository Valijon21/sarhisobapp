from django.contrib.auth import get_user_model
from django.core import signing
from django.db.models import Q
from rest_framework import serializers
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import UserProfile, UserSession
from common.telegram import LOGIN_LINK_SALT

User = get_user_model()


class RegisterSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=150, required=True)
    last_name = serializers.CharField(max_length=150, required=True)
    telegram_handle = serializers.RegexField(r"\A@?[a-zA-Z0-9_]+\Z", max_length=150)

    def validate_telegram_handle(self, value):
        value = value.lower().lstrip("@")
        if (
            User.objects.filter(username__iexact=value).exists()
            or UserProfile.objects.filter(Q(telegram_handle__iexact=value) | Q(telegram_handle__iexact=f"@{value}")).exists()
        ):
            raise serializers.ValidationError("This Telegram handle is already registered.")
        return value


class VerifyOTPSerializer(serializers.Serializer):
    telegram_handle = serializers.RegexField(r"\A@?[a-zA-Z0-9_]+\Z", max_length=150, required=False)
    login_ticket = serializers.CharField(max_length=512, required=False)
    otp_code = serializers.RegexField(r"\A[0-9]{6}\Z")

    def validate_telegram_handle(self, value):
        return value.lower().lstrip("@")

    def validate(self, attrs):
        ticket = attrs.get("login_ticket")
        if ticket:
            try:
                handle = signing.loads(ticket, salt=LOGIN_LINK_SALT, max_age=300)
            except signing.BadSignature as exc:
                raise serializers.ValidationError({"error": "Login havolasi yaroqsiz yoki muddati tugagan."}) from exc
            attrs["telegram_handle"] = self.validate_telegram_handle(handle)
        elif "telegram_handle" not in attrs:
            raise serializers.ValidationError({"error": "Botdagi Login tugmasi orqali kiring."})
        return attrs


class LoginSerializer(serializers.Serializer):
    telegram_handle = serializers.RegexField(r"\A@?[a-zA-Z0-9_]+\Z", max_length=150)

    def validate_telegram_handle(self, value):
        value = value.lower().lstrip("@")
        if (
            not User.objects.filter(username=value.lower()).exists()
            and not UserProfile.objects.filter(telegram_handle__iexact=value).exists()
        ):
            raise serializers.ValidationError("This Telegram handle is not registered.")
        return value


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField(required=True)

    def validate(self, attrs):
        refresh_token = attrs["refresh"]
        try:
            RefreshToken(refresh_token)
        except TokenError:
            raise serializers.ValidationError({"refresh": "Valid refresh token required."})
        return attrs


class PasswordResetSerializer(serializers.Serializer):
    telegram_handle = serializers.CharField(max_length=150, required=True)

    def validate_telegram_handle(self, value):
        if (
            not User.objects.filter(username=value.lower()).exists()
            and not UserProfile.objects.filter(telegram_handle__iexact=value).exists()
        ):
            raise serializers.ValidationError("This Telegram handle is not registered.")
        return value


class UserProfileSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    email = serializers.EmailField(read_only=True)
    telegram_handle = serializers.CharField(max_length=150, required=False)
    telegram_chat_id = serializers.CharField(max_length=100, read_only=True)
    timezone = serializers.CharField(max_length=150, required=False)
    email_notifications = serializers.BooleanField(required=False)
    telegram_notifications = serializers.BooleanField(required=False)
    in_app_notifications = serializers.BooleanField(required=False)
    browser_notifications = serializers.BooleanField(required=False)

    def validate_telegram_handle(self, value):
        user = self.context["request"].user
        # Check uniqueness, excluding the current user's profile
        if UserProfile.objects.exclude(user=user).filter(telegram_handle=value).exists():
            raise serializers.ValidationError("This Telegram handle is already in use.")
        return value

    def validate_timezone(self, value):
        try:
            import zoneinfo

            zoneinfo.ZoneInfo(value)
        except Exception:
            try:
                import pytz

                pytz.timezone(value)
            except Exception:
                raise serializers.ValidationError("Invalid IANA timezone string.")
        return value

    def update(self, instance, validated_data):
        user = instance
        profile = user.profile

        user.first_name = validated_data.get("first_name", user.first_name)
        user.last_name = validated_data.get("last_name", user.last_name)
        user.save()

        profile.telegram_handle = validated_data.get("telegram_handle", profile.telegram_handle)
        profile.timezone = validated_data.get("timezone", profile.timezone)
        profile.email_notifications = validated_data.get("email_notifications", profile.email_notifications)
        profile.telegram_notifications = validated_data.get("telegram_notifications", profile.telegram_notifications)
        profile.in_app_notifications = validated_data.get("in_app_notifications", profile.in_app_notifications)
        profile.browser_notifications = validated_data.get("browser_notifications", profile.browser_notifications)
        profile.save()

        return user


class UserSessionSerializer(serializers.ModelSerializer):
    is_current = serializers.SerializerMethodField()

    class Meta:
        model = UserSession
        fields = (
            "id",
            "ip_address",
            "user_agent",
            "created_at",
            "last_activity",
            "is_current",
        )
        read_only_fields = fields

    def get_is_current(self, obj):
        request = self.context.get("request")
        if not request or not request.auth:
            return False
        current_session_id = None
        if hasattr(request.auth, "payload"):
            current_session_id = request.auth.payload.get("session_id")
        elif hasattr(request.auth, "get"):
            current_session_id = request.auth.get("session_id")
        return str(obj.id) == str(current_session_id)


class RevokeSessionSerializer(serializers.Serializer):
    session_id = serializers.UUIDField(required=True)

    def validate_session_id(self, value):
        user = self.context["request"].user
        try:
            session = UserSession.objects.get(id=value, user=user)
        except UserSession.DoesNotExist:
            raise serializers.ValidationError("Session not found or unauthorized.")
        if not session.is_active:
            raise serializers.ValidationError("Session is already inactive.")
        return value
