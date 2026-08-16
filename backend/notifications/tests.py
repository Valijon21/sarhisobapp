from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import UserProfile
from notifications.models import Notification, NotificationChannel, NotificationDelivery, NotificationStatus
from notifications.services import create_notification_for_reminder
from notifications.tasks import dispatch_delivery_job, process_pending_deliveries
from reminders.models import Reminder

User = get_user_model()


class NotificationAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="notifuser",
            email="notifuser@example.com",
            password="testpassword123",  # nosec
        )
        self.other_user = User.objects.create_user(
            username="othernotif",
            email="othernotif@example.com",
            password="otherpassword123",  # nosec
        )
        self.profile = UserProfile.objects.create(user=self.user, timezone="UTC")

        # Pre-populate some notifications
        self.n1 = Notification.objects.create(
            user=self.user, title="Notification 1", message="Message 1", is_read=False
        )
        self.n2 = Notification.objects.create(user=self.user, title="Notification 2", message="Message 2", is_read=True)
        # Force deterministic date ordering for SQLite tests
        now = timezone.now()
        Notification.objects.filter(id=self.n1.id).update(created_at=now - timedelta(seconds=10))
        Notification.objects.filter(id=self.n2.id).update(created_at=now)
        self.n_other = Notification.objects.create(
            user=self.other_user, title="Other Notification", message="Other Message", is_read=False
        )

    def test_list_notifications_unauthenticated_fails(self):
        url = reverse("notification_list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_notifications_success(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("notification_list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        # Should only return current user's notifications, ordered by -created_at
        self.assertEqual(response.data[0]["title"], "Notification 2")

    def test_list_notifications_filter_is_read(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("notification_list")

        # Filter unread
        response_unread = self.client.get(url + "?is_read=false")
        self.assertEqual(len(response_unread.data), 1)
        self.assertEqual(response_unread.data[0]["id"], str(self.n1.id))

        # Filter read
        response_read = self.client.get(url + "?is_read=true")
        self.assertEqual(len(response_read.data), 1)
        self.assertEqual(response_read.data[0]["id"], str(self.n2.id))

    def test_mark_read_success(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("notification_mark_read", kwargs={"pk": self.n1.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["is_read"])

        self.n1.refresh_from_db()
        self.assertTrue(self.n1.is_read)

    def test_mark_read_unauthorized_fails(self):
        self.client.force_authenticate(user=self.user)
        # Try to mark other user's notification as read
        url = reverse("notification_mark_read", kwargs={"pk": self.n_other.id})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_mark_all_read_success(self):
        self.client.force_authenticate(user=self.user)
        url = reverse("notification_mark_all_read")
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("Barcha unreads", response.data["message"])

        self.n1.refresh_from_db()
        self.n2.refresh_from_db()
        self.assertTrue(self.n1.is_read)
        self.assertTrue(self.n2.is_read)

        # Other user's notification is untouched
        self.n_other.refresh_from_db()
        self.assertFalse(self.n_other.is_read)


class NotificationServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="serviceuser",
            email="serviceuser@example.com",
            password="testpassword123",  # nosec
        )
        self.profile = UserProfile.objects.create(
            user=self.user,
            timezone="UTC",
            email_notifications=True,
            telegram_notifications=False,  # disabled
            in_app_notifications=True,
            browser_notifications=True,
        )
        self.reminder = Reminder.objects.create(
            user=self.user,
            title="Test Service Reminder",
            description="Service reminder description",
            remind_at=timezone.now() + timedelta(hours=1),
        )

    @patch("notifications.tasks.dispatch_delivery_job.delay")
    def test_create_notification_respects_preferences(self, mock_dispatch):
        notification = create_notification_for_reminder(self.reminder)
        self.assertEqual(notification.title, "Test Service Reminder")
        self.assertEqual(notification.message, "Service reminder description")

        deliveries = notification.deliveries.all()
        # In-app (instantly sent), Email (pending), Browser (pending). Telegram (skipped since disabled)
        self.assertEqual(deliveries.count(), 3)

        in_app_del = deliveries.get(channel=NotificationChannel.IN_APP)
        self.assertEqual(in_app_del.status, NotificationStatus.SENT)

        email_del = deliveries.get(channel=NotificationChannel.EMAIL)
        self.assertEqual(email_del.status, NotificationStatus.PENDING)

        browser_del = deliveries.get(channel=NotificationChannel.BROWSER)
        self.assertEqual(browser_del.status, NotificationStatus.PENDING)

        # Verify Celery delay triggered for email and browser
        self.assertEqual(mock_dispatch.call_count, 2)


class NotificationCeleryTasksTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="celeryuser",
            email="celeryuser@example.com",
            password="testpassword123",  # nosec
        )
        self.profile = UserProfile.objects.create(user=self.user, timezone="UTC")
        self.notification = Notification.objects.create(
            user=self.user, title="Celery Task Notif", message="Celery task description"
        )
        self.delivery = NotificationDelivery.objects.create(
            notification=self.notification, channel=NotificationChannel.EMAIL, status=NotificationStatus.PENDING
        )

    def test_dispatch_delivery_success(self):
        dispatch_delivery_job(str(self.delivery.id))
        self.delivery.refresh_from_db()
        self.assertEqual(self.delivery.status, NotificationStatus.SENT)
        self.assertEqual(self.delivery.attempts, 1)
        self.assertIsNotNone(self.delivery.last_attempt)

    @patch("celery.app.task.Task.retry")
    def test_dispatch_delivery_fail_and_retry(self, mock_retry):
        from celery.exceptions import Retry

        mock_retry.side_effect = Retry("Mock retry trigger", None)

        # Create a user named "failuser" specifically to trigger mock failure in _execute_mock_dispatch
        fail_user = User.objects.create_user(
            username="failuser",
            email="failuser@example.com",
            password="testpassword123",  # nosec
        )
        fail_notif = Notification.objects.create(user=fail_user, title="Fail Task", message="Fail task message")
        fail_delivery = NotificationDelivery.objects.create(
            notification=fail_notif, channel=NotificationChannel.TELEGRAM, status=NotificationStatus.PENDING
        )

        with self.assertRaises(Retry):
            dispatch_delivery_job(str(fail_delivery.id))

        fail_delivery.refresh_from_db()

        self.assertEqual(fail_delivery.status, NotificationStatus.FAILED)
        self.assertEqual(fail_delivery.attempts, 1)
        self.assertIn("Mock dispatch error", fail_delivery.error_message)
        # Should call Celery task retry
        mock_retry.assert_called_once()

    @patch("notifications.tasks.dispatch_delivery_job.delay")
    def test_process_pending_deliveries_picks_up_stuck_ones(self, mock_dispatch):
        # Add a failed delivery with < 3 attempts
        failed_del = NotificationDelivery.objects.create(
            notification=self.notification,
            channel=NotificationChannel.TELEGRAM,
            status=NotificationStatus.FAILED,
            attempts=1,
        )
        # Add a failed delivery with >= 3 attempts (should be ignored/pruned)
        max_failed_del = NotificationDelivery.objects.create(
            notification=self.notification,
            channel=NotificationChannel.BROWSER,
            status=NotificationStatus.FAILED,
            attempts=3,
        )

        res = process_pending_deliveries()
        # Should pick up: self.delivery (pending, 0 attempts) and failed_del (failed, 1 attempt). max_failed_del is ignored.
        self.assertEqual(res["retried_count"], 2)
        self.assertEqual(mock_dispatch.call_count, 2)
