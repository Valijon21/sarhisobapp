from datetime import timedelta
from unittest.mock import patch

import requests
from django.conf import settings
from django.core import mail
from django.contrib.auth import get_user_model
from django.db import transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from kombu.exceptions import OperationalError
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import UserProfile, UserSession
from notifications.models import BrowserPushSubscription, Notification, NotificationChannel, NotificationDelivery, NotificationStatus
from notifications.services import create_notification_for_reminder
from notifications.tasks import dispatch_delivery_job, enqueue_delivery, process_pending_deliveries
from reminders.models import Reminder
from reminders.tasks import process_due_reminders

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

    def test_requested_page_preserves_notification_filters(self):
        self.client.force_authenticate(user=self.user)
        page = self.client.get(reverse("notification_list"), {"page": 1, "is_read": "false"})
        self.assertEqual(page.status_code, status.HTTP_200_OK)
        self.assertEqual(page.data["count"], 1)
        self.assertEqual(page.data["results"][0]["id"], str(self.n1.pk))
        self.assertIsNone(page.data["next"])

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

    def test_unread_badge_counts_only_unread_visible_notifications_of_current_user(self):
        url = reverse("notification_unread_count")
        self.assertEqual(self.client.get(url).status_code, status.HTTP_401_UNAUTHORIZED)

        Notification.objects.create(user=self.user, title="Hidden", message="Telegram only", show_in_app=False)
        self.client.force_authenticate(user=self.user)
        response = self.client.get(url)
        self.assertEqual(response.data, {"unread_count": 1})
        self.client.post(reverse("notification_mark_read", kwargs={"pk": self.n1.pk}))
        self.assertEqual(self.client.get(url).data, {"unread_count": 0})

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

    def test_hidden_notification_does_not_appear_in_feed(self):
        self.n1.show_in_app = False
        self.n1.save(update_fields=["show_in_app"])
        self.client.force_authenticate(user=self.user)
        response = self.client.get(reverse("notification_list"))
        self.assertEqual([item["id"] for item in response.data], [str(self.n2.pk)])
        read = self.client.post(reverse("notification_mark_read", args=[self.n1.pk]))
        self.assertEqual(read.status_code, status.HTTP_404_NOT_FOUND)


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

    @patch("notifications.services.enqueue_delivery")
    def test_create_notification_respects_preferences(self, enqueue):
        with self.captureOnCommitCallbacks(execute=True):
            notification = create_notification_for_reminder(self.reminder)

        self.assertEqual(notification.title, self.reminder.title)
        self.assertEqual(notification.message, self.reminder.description)
        self.assertEqual(
            dict(notification.deliveries.values_list("channel", "status")),
            {
                NotificationChannel.IN_APP: NotificationStatus.SENT,
                NotificationChannel.EMAIL: NotificationStatus.FAILED,
                NotificationChannel.BROWSER: NotificationStatus.FAILED,
            },
        )
        enqueue.assert_not_called()

    @override_settings(EMAIL_HOST="smtp.example.invalid", DEFAULT_FROM_EMAIL="notify@example.invalid")
    def test_smtp_enabled_email_is_delivered_once(self):
        with self.captureOnCommitCallbacks(execute=True):
            notification = create_notification_for_reminder(self.reminder)
        delivery = notification.deliveries.get(channel=NotificationChannel.EMAIL)
        self.assertEqual(delivery.status, NotificationStatus.SENT)
        dispatch_delivery_job(str(delivery.pk))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.user.email])


    @patch("notifications.services.enqueue_delivery")
    def test_job_is_only_queued_after_transaction_commit(self, enqueue):
        self.profile.telegram_notifications = True
        self.profile.save(update_fields=["telegram_notifications"])

        with self.captureOnCommitCallbacks(execute=True), transaction.atomic():
            notification = create_notification_for_reminder(self.reminder)
            enqueue.assert_not_called()
        telegram = notification.deliveries.get(channel=NotificationChannel.TELEGRAM)
        enqueue.assert_called_once_with(str(telegram.pk))

        enqueue.reset_mock()
        with self.captureOnCommitCallbacks(execute=True), transaction.atomic():
            rolled_back = create_notification_for_reminder(self.reminder)
            transaction.set_rollback(True)
        enqueue.assert_not_called()
        self.assertFalse(Notification.objects.filter(pk=rolled_back.pk).exists())


@override_settings(WEB_PUSH_PUBLIC_KEY="public", WEB_PUSH_PRIVATE_KEY="private", WEB_PUSH_SUBJECT="mailto:test@example.invalid")
class BrowserPushTests(APITestCase):
    def test_enrollment_accepts_supported_provider_for_authenticated_session(self):
        user = User.objects.create_user(username="push", email="push@example.invalid")
        session = UserSession.objects.create(user=user, refresh_token_id="push-test")
        self.client.force_authenticate(user=user, token={"session_id": str(session.pk)})
        url = reverse("notification_browser_push")
        data = {"endpoint": "https://fcm.googleapis.com/fcm/send/test", "keys": {"p256dh": "A" * 87, "auth": "A" * 22}}
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(BrowserPushSubscription.objects.get().session, session)
        data["endpoint"] = "https://example.invalid/push"
        self.assertEqual(self.client.post(url, data, format="json").status_code, status.HTTP_400_BAD_REQUEST)

    @patch("pywebpush.webpush")
    def test_delivers_only_to_active_sessions(self, push):
        user = User.objects.create_user(username="push-worker", email="worker@example.invalid")
        UserProfile.objects.create(user=user, browser_notifications=True)
        active = UserSession.objects.create(user=user, refresh_token_id="active")
        inactive = UserSession.objects.create(user=user, refresh_token_id="inactive", is_active=False)
        for session in (active, inactive):
            BrowserPushSubscription.objects.create(
                session=session, p256dh="A" * 87, auth="A" * 22,
                endpoint=f"https://fcm.googleapis.com/fcm/send/{session.pk}",
            )
        notification = Notification.objects.create(user=user, title="Push", message="Reminder")
        delivery = NotificationDelivery.objects.create(notification=notification, channel=NotificationChannel.BROWSER)
        push.return_value.status_code = 201
        dispatch_delivery_job(str(delivery.pk))
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, NotificationStatus.SENT)
        push.assert_called_once()
        self.assertTrue(push.call_args.kwargs["subscription_info"]["endpoint"].endswith(str(active.pk)))


@override_settings(TELEGRAM_BOT_TOKEN="test-token", TELEGRAM_PROXY=None)
class TelegramDeliveryTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="telegram-reminders", email="telegram-reminders@example.com")
        self.profile = UserProfile.objects.create(user=self.user, telegram_chat_id="987654321")
        self.notification = Notification.objects.create(user=self.user, title="Meeting", message="Join the meeting")
        self.delivery = NotificationDelivery.objects.create(
            notification=self.notification, channel=NotificationChannel.TELEGRAM
        )

    def test_beat_schedules_reminder_processing_and_delivery_recovery(self):
        tasks = {entry["task"] for entry in settings.CELERY_BEAT_SCHEDULE.values()}
        self.assertIn(process_due_reminders.name, tasks)
        self.assertIn(process_pending_deliveries.name, tasks)

    @patch("common.telegram.requests.post")
    def test_created_reminder_flows_through_scheduler_to_telegram(self, post):
        post.return_value.status_code = 200
        post.return_value.json.return_value = {"ok": True, "result": {"message_id": 42}}
        self.client.force_authenticate(user=self.user)
        due_at = timezone.now() + timedelta(minutes=5)
        response = self.client.post(
            "/api/v1/reminders/",
            {"title": "Uchrashuv", "description": "Jamoa bilan uchrashuv", "remind_at": due_at.isoformat()},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        with patch("reminders.tasks.timezone.now", return_value=due_at), self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(process_due_reminders()["processed_count"], 1)
            self.assertEqual(process_due_reminders()["processed_count"], 0)

        sent = NotificationDelivery.objects.get(notification__title="Uchrashuv", channel=NotificationChannel.TELEGRAM)
        self.assertEqual(sent.status, NotificationStatus.SENT)
        self.assertEqual(sent.provider_message_id, 42)
        post.assert_called_once()
        self.assertEqual(
            post.call_args.kwargs["json"],
            {"chat_id": "987654321", "text": "🔔 Eslatma: Uchrashuv\n\nJamoa bilan uchrashuv"},
        )

    @patch("common.telegram.requests.post")
    def test_a_second_worker_does_not_send_while_claimed_or_after_success(self, post):
        def send(*_args, **_kwargs):
            dispatch_delivery_job(str(self.delivery.pk))
            return post.return_value

        post.return_value.status_code = 200
        post.return_value.json.return_value = {"ok": True, "result": {"message_id": 43}}
        post.side_effect = send

        dispatch_delivery_job(str(self.delivery.pk))
        dispatch_delivery_job(str(self.delivery.pk))
        post.assert_called_once()
        self.delivery.refresh_from_db()
        self.assertEqual(self.delivery.status, NotificationStatus.SENT)
        self.assertEqual(self.delivery.attempts, 1)

    @patch("common.telegram.requests.post")
    def test_rate_limit_is_retried_only_when_due(self, post):
        now = timezone.now()
        post.return_value.status_code = 429
        post.return_value.json.return_value = {"ok": False, "parameters": {"retry_after": 75}}
        with patch("notifications.tasks.timezone.now", return_value=now):
            dispatch_delivery_job(str(self.delivery.pk))
            dispatch_delivery_job(str(self.delivery.pk))
            self.assertEqual(process_pending_deliveries()["retried_count"], 0)
        self.delivery.refresh_from_db()
        self.assertEqual(self.delivery.status, NotificationStatus.PENDING)
        self.assertEqual(self.delivery.retry_at, now + timedelta(seconds=75))
        post.assert_called_once()

        post.return_value.status_code = 200
        post.return_value.json.return_value = {"ok": True, "result": {"message_id": 44}}
        with patch("notifications.tasks.timezone.now", return_value=self.delivery.retry_at):
            self.assertEqual(process_pending_deliveries()["retried_count"], 1)
        self.delivery.refresh_from_db()
        self.assertEqual(self.delivery.status, NotificationStatus.SENT)
        self.assertEqual(self.delivery.attempts, 2)

    @patch("common.telegram.requests.post", side_effect=requests.ConnectTimeout)
    def test_retries_stop_after_three_attempts(self, post):
        NotificationDelivery.objects.filter(pk=self.delivery.pk).update(attempts=2)
        dispatch_delivery_job(str(self.delivery.pk))
        self.delivery.refresh_from_db()
        self.assertEqual(self.delivery.attempts, 3)
        self.assertEqual(self.delivery.status, NotificationStatus.FAILED)
        self.assertEqual(process_pending_deliveries()["retried_count"], 0)
        post.assert_called_once()

    @patch("common.telegram.requests.post", side_effect=requests.ReadTimeout)
    def test_uncertain_delivery_is_not_sent_again(self, post):
        dispatch_delivery_job(str(self.delivery.pk))
        dispatch_delivery_job(str(self.delivery.pk))
        self.delivery.refresh_from_db()
        self.assertEqual(self.delivery.status, NotificationStatus.UNKNOWN)
        self.assertEqual(process_pending_deliveries()["retried_count"], 0)
        post.assert_called_once()

    @patch("common.telegram.requests.post")
    def test_unlinked_recipient_is_never_contacted(self, post):
        self.profile.telegram_chat_id = None
        self.profile.save(update_fields=["telegram_chat_id"])
        dispatch_delivery_job(str(self.delivery.pk))
        self.delivery.refresh_from_db()
        self.assertEqual(self.delivery.status, NotificationStatus.FAILED)
        self.assertEqual(self.delivery.error_message, "telegram_private_chat_not_linked")
        post.assert_not_called()

    @patch("notifications.tasks.dispatch_delivery_job.apply_async", side_effect=OperationalError("Broker unavailable"))
    def test_broker_failure_leaves_delivery_pending_for_recovery(self, publish):
        self.assertFalse(enqueue_delivery(str(self.delivery.pk)))
        publish.side_effect = None
        self.assertEqual(process_pending_deliveries()["retried_count"], 1)
        self.delivery.refresh_from_db()
        self.assertEqual(self.delivery.status, NotificationStatus.PENDING)
        self.assertEqual(self.delivery.attempts, 0)

    @patch("notifications.tasks.dispatch_delivery_job.apply_async")
    def test_abandoned_claim_becomes_unknown(self, publish):
        NotificationDelivery.objects.filter(pk=self.delivery.pk).update(
            status=NotificationStatus.PROCESSING, last_attempt=timezone.now() - timedelta(minutes=6)
        )
        self.assertEqual(process_pending_deliveries()["retried_count"], 0)
        self.delivery.refresh_from_db()
        self.assertEqual(self.delivery.status, NotificationStatus.UNKNOWN)
        publish.assert_not_called()
