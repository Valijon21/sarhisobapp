from datetime import timedelta

import structlog
from celery import shared_task
from django.db import transaction
from django.utils import timezone

from notifications.services import create_notification_for_reminder
from reminders.models import Reminder, ReminderStatus
from reminders.services import schedule_next_occurrence, trigger_reminder_occurrence

logger = structlog.get_logger(__name__)


@shared_task
def process_due_reminders():
    """Create delivery records for due reminders and advance recurring reminders."""
    now = timezone.now()
    threshold = now - timedelta(minutes=15)

    processed_count = 0
    missed_count = 0

    with transaction.atomic():
        # Select pending and snoozed reminders that are due with database row locks
        due_reminders = (
            Reminder.objects.select_for_update(skip_locked=True)
            .filter(status__in=[ReminderStatus.PENDING, ReminderStatus.SNOOZED], remind_at__lte=now)
            .order_by("remind_at")
        )

        for reminder in due_reminders:
            if reminder.remind_at < threshold:
                # Mark as MISSED
                reminder.status = ReminderStatus.MISSED
                reminder.save()
                missed_count += 1
                logger.warn(
                    "Eslatma muddati o'tib ketganligi sababli 'MISSED' deb belgilandi",
                    user=reminder.user.email,
                    reminder_id=str(reminder.id),
                    remind_at=reminder.remind_at.isoformat(),
                )

                next_reminder = schedule_next_occurrence(reminder)
                if next_reminder:
                    logger.info(
                        "missed_reminder_rescheduled",
                        reminder_id=str(reminder.id),
                        next_reminder_id=str(next_reminder.id),
                    )
                continue

            next_reminder = trigger_reminder_occurrence(reminder)
            create_notification_for_reminder(reminder)
            processed_count += 1
            logger.info(
                "reminder_delivery_created",
                reminder_id=str(reminder.id),
                next_reminder_id=str(next_reminder.id) if next_reminder else None,
            )

    return {"processed_count": processed_count, "missed_count": missed_count}
