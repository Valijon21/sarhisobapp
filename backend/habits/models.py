from django.contrib.auth import get_user_model
from django.db import models

from common.models import UUIDModel

User = get_user_model()


class RecurrenceType(models.TextChoices):
    DAILY = "daily", "Daily"
    WEEKLY = "weekly", "Weekly"


class Habit(UUIDModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="habits")
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    recurrence_type = models.CharField(
        max_length=15, choices=RecurrenceType.choices, default=RecurrenceType.DAILY, db_index=True
    )
    streak_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "habit"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} (Streak: {self.streak_count})"


class HabitCompletion(UUIDModel):
    habit = models.ForeignKey(Habit, on_delete=models.CASCADE, related_name="completions")
    completed_date = models.DateField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "habit_completion"
        unique_together = ("habit", "completed_date")
        ordering = ["-completed_date"]

    def __str__(self):
        return f"{self.habit.title} completed on {self.completed_date}"
