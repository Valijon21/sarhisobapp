from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from calendar_events.models import CalendarEvent
from reminders.models import Reminder

User = get_user_model()


class CalendarEventModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="password123")  # nosec

    def test_create_calendar_event(self):
        now = timezone.now()
        event = CalendarEvent.objects.create(
            user=self.user,
            title="Meeting",
            description="Discussing stuff",
            start_time=now,
            end_time=now + timedelta(hours=1),
            location="Office",
            color="#4f46e5",
        )
        self.assertEqual(event.title, "Meeting")
        self.assertEqual(event.user, self.user)
        self.assertIn("Meeting", str(event))


class CalendarEventAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="password123")  # nosec
        self.client.force_authenticate(user=self.user)
        self.now = timezone.now()

    def test_create_event_via_api_success(self):
        payload = {
            "title": "Standalone Event",
            "start_time": self.now.isoformat(),
            "end_time": (self.now + timedelta(hours=2)).isoformat(),
            "color": "#10b981",
        }
        res = self.client.post("/api/v1/calendar-events/", payload)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["title"], "Standalone Event")

    def test_create_event_invalid_timeline_error(self):
        payload = {
            "title": "Invalid Event",
            "start_time": (self.now + timedelta(hours=2)).isoformat(),
            "end_time": self.now.isoformat(),
            "color": "#10b981",
        }
        res = self.client.post("/api/v1/calendar-events/", payload)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_event_reminders_link(self):
        event = CalendarEvent.objects.create(
            user=self.user, title="Important Sync", start_time=self.now, end_time=self.now + timedelta(hours=1)
        )
        reminder = Reminder.objects.create(
            user=self.user,
            calendar_event=event,
            title="Eslatma: Important Sync",
            remind_at=self.now - timedelta(minutes=15),
        )
        self.assertEqual(reminder.calendar_event, event)
        self.assertIn(reminder, event.reminders.all())
