import structlog
from django.conf import settings
from django.db import transaction

from notifications.browser_push import browser_push_configured
from notifications.models import Notification, NotificationChannel, NotificationDelivery, NotificationStatus
from notifications.tasks import enqueue_delivery
from reminders.models import Reminder

logger = structlog.get_logger(__name__)


@transaction.atomic
def create_notification_for_reminder(reminder: Reminder) -> Notification:
    """
    Creates a Notification and corresponding NotificationDelivery entries
    based on the user's notification preferences.
    """
    user = reminder.user
    profile = getattr(user, "profile", None)

    show_in_app = not profile or profile.in_app_notifications
    notification = Notification.objects.create(
        user=user,
        title=reminder.title,
        message=reminder.description or f"Eslatma: {reminder.title}",
        show_in_app=show_in_app,
    )

    deliveries = []

    if show_in_app:
        deliveries.append(
            NotificationDelivery(
                notification=notification,
                channel=NotificationChannel.IN_APP,
                status=NotificationStatus.SENT,
                attempts=1,
            )
        )

    if profile and profile.email_notifications:
        email_configured = settings.EMAIL_HOST and settings.DEFAULT_FROM_EMAIL
        deliveries.append(
            NotificationDelivery(
                notification=notification,
                channel=NotificationChannel.EMAIL,
                status=NotificationStatus.PENDING if email_configured else NotificationStatus.FAILED,
                error_message=None if email_configured else "email_delivery_not_configured",
            )
        )

    if profile and profile.telegram_notifications:
        deliveries.append(
            NotificationDelivery(
                notification=notification, channel=NotificationChannel.TELEGRAM, status=NotificationStatus.PENDING
            )
        )

    if profile and profile.browser_notifications:
        push_configured = browser_push_configured()
        deliveries.append(
            NotificationDelivery(
                notification=notification,
                channel=NotificationChannel.BROWSER,
                status=NotificationStatus.PENDING if push_configured else NotificationStatus.FAILED,
                error_message=None if push_configured else "browser_push_not_configured",
            )
        )

    if deliveries:
        NotificationDelivery.objects.bulk_create(deliveries)

    for delivery in deliveries:
        if delivery.status == NotificationStatus.PENDING:
            delivery_id = str(delivery.pk)
            transaction.on_commit(lambda delivery_id=delivery_id: enqueue_delivery(delivery_id))

    logger.info(
        "notification_created",
        notification_id=str(notification.id),
        delivery_channels=[delivery.channel for delivery in deliveries],
    )

    return notification
