from datetime import timedelta

import structlog
from celery import shared_task
from django.db import transaction
from django.utils import timezone

from reminders.models import Reminder, ReminderStatus
from reminders.services import calculate_next_occurrence, trigger_reminder_occurrence

logger = structlog.get_logger(__name__)


@shared_task
def process_due_reminders():
    """
    Periodic background task checking for due reminders, executing occurrence updates,
    and handling missed reminder transitions state-safely.
    """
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

                # Spawns next recurrence if scheduled template has rules
                if reminder.recurrence_rule:
                    next_remind_at = calculate_next_occurrence(reminder.recurrence_rule, reminder.remind_at)
                    if next_remind_at:
                        Reminder.objects.create(
                            user=reminder.user,
                            task=reminder.task,
                            title=reminder.title,
                            description=reminder.description,
                            remind_at=next_remind_at,
                            recurrence_type=reminder.recurrence_type,
                            recurrence_rule=reminder.recurrence_rule,
                            pre_reminder_offset=reminder.pre_reminder_offset,
                            status=ReminderStatus.PENDING,
                            snooze_count=0,
                        )
                        logger.info(
                            "Takrorlanuvchi eslatma keyingi muddat uchun rejalashtirildi (MISSED holatidan so'ng)",
                            user=reminder.user.email,
                            next_remind_at=next_remind_at.isoformat(),
                        )
            else:
                # Execute and transition
                from notifications.services import create_notification_for_reminder

                if reminder.recurrence_rule:
                    next_reminder = trigger_reminder_occurrence(reminder)
                    create_notification_for_reminder(reminder)
                    processed_count += 1
                    logger.info(
                        "Takrorlanuvchi eslatma faollashtirildi",
                        user=reminder.user.email,
                        reminder_id=str(reminder.id),
                        next_reminder_id=str(next_reminder.id) if next_reminder else None,
                    )
                else:
                    reminder.status = ReminderStatus.SENT
                    reminder.save()
                    create_notification_for_reminder(reminder)
                    processed_count += 1
                    logger.info(
                        "Eslatma muvaffaqiyatli yuborildi (One-time)",
                        user=reminder.user.email,
                        reminder_id=str(reminder.id),
                    )

    return {"processed_count": processed_count, "missed_count": missed_count}
