import structlog
from celery import shared_task
from django.db import transaction
from django.utils import timezone

from notifications.models import NotificationDelivery, NotificationStatus

logger = structlog.get_logger(__name__)


@shared_task(bind=True, max_retries=3)
def dispatch_delivery_job(self, delivery_id: str):
    """
    Background worker job that locks and dispatches a single notification delivery.
    Separates database locks from network calls to avoid long-lived locks and transaction rollbacks.
    """
    # 1. Fetch, lock, and increment attempts in a short transaction
    with transaction.atomic():
        try:
            delivery = NotificationDelivery.objects.select_for_update(skip_locked=True).get(id=delivery_id)
        except NotificationDelivery.DoesNotExist:
            logger.error("Yuboriladigan bildirishnoma yetkazib berish yozuvi topilmadi", delivery_id=delivery_id)
            return

        if delivery.status == NotificationStatus.SENT:
            return

        delivery.attempts += 1
        delivery.last_attempt = timezone.now()
        delivery.save()

    # 2. Execute mock dispatch outside of database transaction
    exc_to_raise = None
    try:
        _execute_mock_dispatch(delivery)
        status = NotificationStatus.SENT
        error = None
    except Exception as exc:
        status = NotificationStatus.FAILED
        error = str(exc)
        exc_to_raise = exc

    # 3. Save result back to database
    with transaction.atomic():
        # Re-fetch delivery to update its status safely
        try:
            delivery = NotificationDelivery.objects.select_for_update().get(id=delivery_id)
            delivery.status = status
            delivery.error_message = error
            delivery.save()
        except NotificationDelivery.DoesNotExist:
            logger.error("Yetkazib berish yozuvini yakunlashda xatolik: yozuv topilmadi", delivery_id=delivery_id)
            return

    if status == NotificationStatus.SENT:
        logger.info(
            "Bildirishnoma muvaffaqiyatli tarqatildi (Mock)",
            channel=delivery.channel,
            delivery_id=str(delivery.id),
            notification_id=str(delivery.notification.id),
        )
    else:
        logger.warn(
            "Bildirishnomani yuborishda xatolik yuz berdi",
            channel=delivery.channel,
            delivery_id=str(delivery.id),
            error=error,
        )
        if delivery.attempts < 3 and exc_to_raise:
            raise self.retry(exc=exc_to_raise, countdown=5)


@shared_task
def process_pending_deliveries():
    """
    Periodic task that performs recovery by retrying pending or failed deliveries.
    """
    with transaction.atomic():
        deliveries = NotificationDelivery.objects.select_for_update(skip_locked=True).filter(
            status__in=[NotificationStatus.PENDING, NotificationStatus.FAILED], attempts__lt=3
        )

        retry_count = 0
        for delivery in deliveries:
            dispatch_delivery_job.delay(str(delivery.id))
            retry_count += 1

        if retry_count > 0:
            logger.info("Muddati o'tgan yoki muvaffaqiyatsiz bildirishnomalar qayta faollashtirildi", count=retry_count)

    return {"retried_count": retry_count}


def _execute_mock_dispatch(delivery: NotificationDelivery):
    """
    Mock dispatcher for channels.
    """
    user = delivery.notification.user
    # Simulation: if username is "failuser", let's fail it on purpose to test error handling and retries!
    if user.username == "failuser":
        raise Exception("Mock dispatch error: server returned 503 Service Unavailable")

    # In production, SMTP or Telegram Bot API or WebPush push services are invoked here.
    pass
