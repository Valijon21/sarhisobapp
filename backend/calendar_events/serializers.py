from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from calendar_events.models import CalendarEvent
from reminders.models import Reminder


class CalendarEventSerializer(serializers.ModelSerializer):
    create_reminder = serializers.BooleanField(write_only=True, required=False)

    class Meta:
        model = CalendarEvent
        fields = (
            "id",
            "title",
            "description",
            "start_time",
            "end_time",
            "location",
            "color",
            "create_reminder",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def validate(self, attrs):
        if self.instance and "create_reminder" in attrs:
            raise serializers.ValidationError({"create_reminder": "Eslatma faqat yangi hodisa yaratishda qo'shiladi."})

        start_time = attrs.get("start_time", getattr(self.instance, "start_time", None))
        end_time = attrs.get("end_time", getattr(self.instance, "end_time", None))

        if start_time and end_time and start_time >= end_time:
            raise serializers.ValidationError("start_time end_time dan oldin bo'lishi kerak.")

        return attrs

    @transaction.atomic
    def create(self, validated_data):
        create_reminder = validated_data.pop("create_reminder", False)
        event = super().create(validated_data)
        if create_reminder:
            now = timezone.now()
            remind_at = event.start_time - timedelta(minutes=15)
            if remind_at < now + timedelta(seconds=5):
                remind_at = now + timedelta(seconds=10)
            Reminder.objects.create(
                user=event.user,
                calendar_event=event,
                title=f"Eslatma: {event.title}"[:255],
                description=event.description,
                remind_at=remind_at,
            )
        return event
