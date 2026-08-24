from django.contrib.auth import get_user_model
from django.db import models

from common.models import UUIDModel
from tasks.models import Task

User = get_user_model()


class RecurrenceType(models.TextChoices):
    ONE_TIME = "one_time", "One Time"
    DAILY = "daily", "Daily"
    WEEKLY = "weekly", "Weekly"
    MONTHLY = "monthly", "Monthly"
    CUSTOM = "custom", "Custom"


class ReminderStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    SENT = "sent", "Sent"
    SNOOZED = "snoozed", "Snoozed"
    MISSED = "missed", "Missed"


class RecurrenceRule(UUIDModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="recurrence_rules")
    recurrence_type = models.CharField(
        max_length=15, choices=RecurrenceType.choices, default=RecurrenceType.ONE_TIME, db_index=True
    )
    interval = models.PositiveIntegerField(default=1)
    days_of_week = models.CharField(max_length=50, blank=True, null=True)  # e.g. "0,2,4" where 0=Mon, 6=Sun
    day_of_month = models.PositiveIntegerField(blank=True, null=True)  # 1-31
    month_of_year = models.PositiveIntegerField(blank=True, null=True)  # 1-12
    end_datetime = models.DateTimeField(blank=True, null=True)
    end_count = models.PositiveIntegerField(blank=True, null=True)

    class Meta:
        db_table = "recurrence_rule"

    def __str__(self):
        return f"Rule {self.recurrence_type} (Interval: {self.interval})"


class Reminder(UUIDModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reminders")
    task = models.ForeignKey(Task, on_delete=models.CASCADE, null=True, blank=True, related_name="reminders")
    calendar_event = models.ForeignKey(
        "calendar_events.CalendarEvent", on_delete=models.CASCADE, null=True, blank=True, related_name="reminders"
    )
    habit = models.ForeignKey("habits.Habit", on_delete=models.CASCADE, null=True, blank=True, related_name="reminders")
    audio_file = models.ForeignKey(
        "notes.MediaAsset", on_delete=models.SET_NULL, null=True, blank=True, related_name="reminders"
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    remind_at = models.DateTimeField(db_index=True)
    recurrence_type = models.CharField(
        max_length=15, choices=RecurrenceType.choices, default=RecurrenceType.ONE_TIME, db_index=True
    )
    recurrence_rule = models.ForeignKey(
        RecurrenceRule, on_delete=models.SET_NULL, null=True, blank=True, related_name="reminders"
    )
    pre_reminder_offset = models.DurationField(null=True, blank=True)
    snooze_count = models.PositiveIntegerField(default=0)
    status = models.CharField(
        max_length=15, choices=ReminderStatus.choices, default=ReminderStatus.PENDING, db_index=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "reminder"
        ordering = ["remind_at"]

    def save(self, *args, **kwargs):
        if self.task and self.task.due_at and self.pre_reminder_offset:
            self.remind_at = self.task.due_at - self.pre_reminder_offset
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} at {self.remind_at}"


class ReminderShare(UUIDModel):
    reminder = models.ForeignKey(Reminder, on_delete=models.CASCADE, related_name="shares")
    shared_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="shared_reminders_sent")
    shared_with = models.ForeignKey(User, on_delete=models.CASCADE, related_name="shared_reminders_received")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "reminder_share"
        unique_together = ("reminder", "shared_with")

    def __str__(self):
        return f"Reminder '{self.reminder.title}' shared with {self.shared_with.email}"



from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender=Task)
def update_task_reminders(sender, instance, **kwargs):
    """
    If a task's due_at has been updated, automatically adjust the remind_at times
    for all associated reminders that use a pre-reminder offset.
    """
    reminders = instance.reminders.filter(pre_reminder_offset__isnull=False)
    for reminder in reminders:
        reminder.save()
