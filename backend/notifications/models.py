from typing import ClassVar

from django.contrib.auth import get_user_model
from django.db import models

from common.models import UUIDModel

User = get_user_model()


class BrowserPushSubscription(UUIDModel):
    session = models.OneToOneField("accounts.UserSession", on_delete=models.CASCADE, related_name="push_subscription")
    endpoint = models.URLField(max_length=500, unique=True)
    p256dh = models.CharField(max_length=128)
    auth = models.CharField(max_length=64)


class NotificationChannel(models.TextChoices):
    IN_APP = "in_app", "In-App"
    EMAIL = "email", "Email"  # retired channel; kept so old delivery rows still validate
    TELEGRAM = "telegram", "Telegram"
    BROWSER = "browser", "Browser"


class NotificationStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    PROCESSING = "processing", "Processing"
    SENT = "sent", "Sent"
    FAILED = "failed", "Failed"
    UNKNOWN = "unknown", "Unknown"


class Notification(UUIDModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=255)
    message = models.TextField()
    show_in_app = models.BooleanField(default=True)
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "notification"
        ordering: ClassVar[list[str]] = ["-created_at"]

    def __str__(self):
        return f"Notification {self.id} for {self.user.email}: {self.title}"


class NotificationDelivery(UUIDModel):
    notification = models.ForeignKey(Notification, on_delete=models.CASCADE, related_name="deliveries")
    channel = models.CharField(max_length=20, choices=NotificationChannel.choices, db_index=True)
    status = models.CharField(
        max_length=20, choices=NotificationStatus.choices, default=NotificationStatus.PENDING, db_index=True
    )
    attempts = models.PositiveIntegerField(default=0)
    last_attempt = models.DateTimeField(null=True, blank=True)
    retry_at = models.DateTimeField(null=True, blank=True)
    provider_message_id = models.PositiveBigIntegerField(null=True, blank=True)
    error_message = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "notification_delivery"
        unique_together = ("notification", "channel")
        indexes: ClassVar[list[models.Index]] = [models.Index(fields=["status", "retry_at"], name="notif_delivery_status_retry")]

    def __str__(self):
        return f"Delivery {self.id} via {self.channel}: {self.status}"
