from datetime import timedelta
from smtplib import SMTPException

import structlog
from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.db.models import F, Q
from django.utils import timezone
from kombu.exceptions import KombuError

from common.telegram import TelegramDeliveryError, send_telegram_reminder
from notifications.browser_push import send_browser_notification
from notifications.models import NotificationChannel, NotificationDelivery, NotificationStatus

logger = structlog.get_logger(__name__)
MAX_ATTEMPTS = 3
MAX_PROCESSING_TIME = timedelta(minutes=5)
RECOVERY_BATCH_SIZE = 100


def ready_deliveries(now):
    return NotificationDelivery.objects.filter(
        status=NotificationStatus.PENDING,
        channel__in=[NotificationChannel.TELEGRAM, NotificationChannel.EMAIL, NotificationChannel.BROWSER],
        attempts__lt=MAX_ATTEMPTS,
    ).filter(Q(retry_at__isnull=True) | Q(retry_at__lte=now))


@shared_task
def dispatch_delivery_job(delivery_id: str):
    claimed_at = timezone.now()
    claimed = ready_deliveries(claimed_at).filter(pk=delivery_id).update(
        status=NotificationStatus.PROCESSING,
        attempts=F("attempts") + 1,
        last_attempt=claimed_at,
        updated_at=claimed_at,
        retry_at=None,
    )
    if not claimed:
        return

    active_delivery = NotificationDelivery.objects.filter(
        pk=delivery_id, status=NotificationStatus.PROCESSING, last_attempt=claimed_at
    )
    delivery = active_delivery.select_related("notification__user__profile").first()
    if delivery is None:
        return

    notification = delivery.notification
    profile = getattr(notification.user, "profile", None)
    try:
        if delivery.channel == NotificationChannel.EMAIL:
            message_id = None
            if not profile or not profile.email_notifications:
                raise TelegramDeliveryError("email_notifications_disabled")
            recipient = notification.user.email
            if not recipient or recipient.rpartition("@")[2].lower().endswith(".local"):
                raise TelegramDeliveryError("email_recipient_not_configured")
            if not settings.EMAIL_HOST or not settings.DEFAULT_FROM_EMAIL:
                raise TelegramDeliveryError("email_delivery_not_configured")
            try:
                subject = " ".join(notification.title.splitlines())
                accepted = send_mail(subject, notification.message, settings.DEFAULT_FROM_EMAIL, [recipient])
            except (SMTPException, OSError) as exc:
                raise TelegramDeliveryError("email_response_unconfirmed", uncertain=True) from exc
            if not accepted:
                raise TelegramDeliveryError("email_delivery_rejected")
        elif delivery.channel == NotificationChannel.BROWSER:
            message_id = None
            if not profile or not profile.browser_notifications:
                raise TelegramDeliveryError("browser_notifications_disabled")
            send_browser_notification(notification)
        else:
            if not profile or not profile.telegram_notifications:
                raise TelegramDeliveryError("telegram_notifications_disabled")
            message_id = send_telegram_reminder(profile.telegram_chat_id, notification.title, notification.message)
    except TelegramDeliveryError as exc:
        status = NotificationStatus.UNKNOWN if exc.uncertain else NotificationStatus.FAILED
        retry_at = None
        if exc.retry_after is not None and delivery.attempts < MAX_ATTEMPTS:
            status = NotificationStatus.PENDING
            retry_at = timezone.now() + timedelta(seconds=exc.retry_after)
        active_delivery.update(status=status, error_message=str(exc), retry_at=retry_at, updated_at=timezone.now())
        logger.warning("notification_delivery_unsuccessful", delivery_id=delivery_id, status=status, reason=str(exc))
        return

    active_delivery.update(
        status=NotificationStatus.SENT,
        provider_message_id=message_id,
        error_message=None,
        updated_at=timezone.now(),
    )


def enqueue_delivery(delivery_id: str) -> bool:
    try:
        dispatch_delivery_job.apply_async(args=[delivery_id], retry=False)
        return True
    except (KombuError, OSError) as exc:
        logger.warning("notification_broker_unavailable", delivery_id=delivery_id, error_type=type(exc).__name__)
        return False


@shared_task
def process_pending_deliveries():
    now = timezone.now()
    # A crashed worker may already have sent the message. Do not send it a second time.
    stale_count = NotificationDelivery.objects.filter(
        status=NotificationStatus.PROCESSING, last_attempt__lte=now - MAX_PROCESSING_TIME
    ).update(status=NotificationStatus.UNKNOWN, error_message="delivery_worker_interrupted", updated_at=now)
    if stale_count:
        logger.warning("notification_deliveries_unconfirmed", count=stale_count)

    delivery_ids = list(ready_deliveries(now).order_by("created_at", "pk").values_list("pk", flat=True)[:RECOVERY_BATCH_SIZE])
    queued = 0
    for delivery_id in delivery_ids:
        if not enqueue_delivery(str(delivery_id)):
            break
        queued += 1
    return {"retried_count": queued}
