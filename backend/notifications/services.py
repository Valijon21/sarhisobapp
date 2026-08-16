import structlog

from notifications.models import Notification, NotificationChannel, NotificationDelivery, NotificationStatus
from reminders.models import Reminder

logger = structlog.get_logger(__name__)


def create_notification_for_reminder(reminder: Reminder) -> Notification:
    """
    Creates a Notification and corresponding NotificationDelivery entries
    based on the user's notification preferences.
    """
    user = reminder.user
    profile = getattr(user, "profile", None)

    # 1. Create the parent logical Notification
    notification = Notification.objects.create(
        user=user, title=reminder.title, message=reminder.description or f"Eslatma: {reminder.title}"
    )

    deliveries = []

    # 2. Check and schedule for In-App feed
    if not profile or profile.in_app_notifications:
        # In-App doesn't require a retry worker delivery job since we display it immediately in views,
        # but cataloging it as SENT delivery makes auditing straightforward.
        deliveries.append(
            NotificationDelivery(
                notification=notification,
                channel=NotificationChannel.IN_APP,
                status=NotificationStatus.SENT,
                attempts=1,
            )
        )

    # 3. Check and schedule for Email
    if profile and profile.email_notifications:
        deliveries.append(
            NotificationDelivery(
                notification=notification, channel=NotificationChannel.EMAIL, status=NotificationStatus.PENDING
            )
        )

    # 4. Check and schedule for Telegram
    if profile and profile.telegram_notifications:
        deliveries.append(
            NotificationDelivery(
                notification=notification, channel=NotificationChannel.TELEGRAM, status=NotificationStatus.PENDING
            )
        )

    # 5. Check and schedule for Browser
    if profile and profile.browser_notifications:
        deliveries.append(
            NotificationDelivery(
                notification=notification, channel=NotificationChannel.BROWSER, status=NotificationStatus.PENDING
            )
        )

    # Bulk create deliveries
    if deliveries:
        NotificationDelivery.objects.bulk_create(deliveries)

    # 6. Trigger Celery tasks for pending deliveries
    from notifications.tasks import dispatch_delivery_job

    pending_deliveries = notification.deliveries.filter(status=NotificationStatus.PENDING)
    for delivery in pending_deliveries:
        dispatch_delivery_job.delay(str(delivery.id))

    logger.info(
        "Bildirishnoma yaratildi va xizmat tarmoqlariga yuborildi",
        user=user.email,
        notification_id=str(notification.id),
        delivery_channels=[d.channel for d in pending_deliveries],
    )

    return notification
