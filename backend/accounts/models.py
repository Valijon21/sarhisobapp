import hashlib
import secrets
from datetime import timedelta
from typing import ClassVar

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone

from common.models import UUIDModel

DEFAULT_TIMEZONE = "Asia/Tashkent"


class User(AbstractUser, UUIDModel):
    email = models.EmailField(unique=True)

    class Meta:
        db_table = "auth_user"

    def __str__(self):
        return self.username


class UserProfile(UUIDModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    timezone = models.CharField(max_length=150, default=DEFAULT_TIMEZONE)
    telegram_handle = models.CharField(max_length=150, blank=True, null=True, unique=True)
    telegram_chat_id = models.CharField(max_length=100, blank=True, null=True)
    otp_code = models.CharField(max_length=6, blank=True, null=True)
    otp_expiry = models.DateTimeField(blank=True, null=True)
    otp_attempts = models.PositiveSmallIntegerField(default=0)
    login_token_hash = models.CharField(max_length=64, blank=True, null=True, unique=True)
    login_token_expiry = models.DateTimeField(blank=True, null=True)
    telegram_notifications = models.BooleanField(default=True)
    in_app_notifications = models.BooleanField(default=True)
    browser_notifications = models.BooleanField(default=True)

    class Meta:
        db_table = "user_profile"

    def __str__(self):
        return f"{self.user.username}'s profile"

    LOGIN_TOKEN_TTL = timedelta(minutes=2)

    @staticmethod
    def hash_login_token(token):
        return hashlib.sha256(token.encode()).hexdigest()

    def issue_login_token(self):
        """One-click login link secret. Single use, short-lived; the raw value is never stored."""
        token = secrets.token_urlsafe(32)
        self.login_token_hash = self.hash_login_token(token)
        self.login_token_expiry = timezone.now() + self.LOGIN_TOKEN_TTL
        self.save(update_fields=["login_token_hash", "login_token_expiry"])
        return token


class UserSession(UUIDModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sessions")
    refresh_token_id = models.CharField(max_length=255, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_activity = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "user_session"
        ordering: ClassVar[list[str]] = ["-created_at"]

    def __str__(self):
        return f"Session {self.id} for {self.user.username}"


class TelegramChat(UUIDModel):
    username = models.CharField(max_length=150, unique=True)
    chat_id = models.CharField(max_length=100)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "telegram_chat"

    def __str__(self):
        return f"@{self.username} -> {self.chat_id}"
