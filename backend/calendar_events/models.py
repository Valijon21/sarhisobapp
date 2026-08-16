from django.contrib.auth import get_user_model
from django.db import models

from common.models import UUIDModel

User = get_user_model()


class CalendarEvent(UUIDModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="calendar_events")
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    start_time = models.DateTimeField(db_index=True)
    end_time = models.DateTimeField(db_index=True)
    location = models.CharField(max_length=255, blank=True, null=True)
    color = models.CharField(max_length=50, default="#4f46e5")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "calendar_event"
        ordering = ["start_time"]

    def __str__(self):
        return f"{self.title} ({self.start_time.strftime('%Y-%m-%d %H:%M')})"
