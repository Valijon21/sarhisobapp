from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from calendar_events.models import CalendarEvent
from habits.models import Habit
from notes.models import MediaAsset
from reminders.models import RecurrenceType, Reminder, ReminderStatus
from tasks.models import Task

User = get_user_model()


class ReminderModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser",
            email="testuser@example.com",
            password="testpassword123",  # nosec
        )
        self.task = Task.objects.create(
            user=self.user, title="Reminder Attached Task", description="Testing task description"
        )

    def test_create_reminder_minimal(self):
        remind_time = timezone.now() + timedelta(hours=2)
        reminder = Reminder.objects.create(user=self.user, title="Simple Reminder", remind_at=remind_time)

        self.assertIsNotNone(reminder.id)
        self.assertEqual(reminder.user, self.user)
        self.assertIsNone(reminder.task)
        self.assertEqual(reminder.title, "Simple Reminder")
        self.assertEqual(reminder.remind_at, remind_time)
        self.assertEqual(reminder.recurrence_type, RecurrenceType.ONE_TIME)
        self.assertEqual(reminder.snooze_count, 0)
        self.assertEqual(reminder.status, ReminderStatus.PENDING)
        self.assertIsNotNone(reminder.created_at)

    def test_create_reminder_with_task(self):
        remind_time = timezone.now() + timedelta(days=1)
        reminder = Reminder.objects.create(
            user=self.user,
            task=self.task,
            title="Task Reminder",
            remind_at=remind_time,
            recurrence_type=RecurrenceType.DAILY,
            status=ReminderStatus.SNOOZED,
            snooze_count=2,
        )

        self.assertIsNotNone(reminder.id)
        self.assertEqual(reminder.task, self.task)
        self.assertEqual(reminder.recurrence_type, RecurrenceType.DAILY)
        self.assertEqual(reminder.status, ReminderStatus.SNOOZED)
        self.assertEqual(reminder.snooze_count, 2)


from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


class ReminderAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser",
            email="testuser@example.com",
            password="testpassword123",  # nosec
        )
        self.other_user = User.objects.create_user(
            username="otheruser",
            email="otheruser@example.com",
            password="otherpassword123",  # nosec
        )
        self.task = Task.objects.create(user=self.user, title="My Task")
        self.other_task = Task.objects.create(user=self.other_user, title="Other's Task")

    def test_list_reminders_unauthenticated_fails(self):
        url = reverse("reminder_list_create")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_reminder_future_success(self):
        self.client.force_authenticate(user=self.user)
        remind_time = timezone.now() + timedelta(hours=5)
        data = {"title": "Future Reminder", "remind_at": remind_time.isoformat(), "task": str(self.task.id)}
        url = reverse("reminder_list_create")
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["title"], "Future Reminder")
        self.assertEqual(str(response.data["task"]), str(self.task.id))

    def test_create_reminder_past_fails(self):
        self.client.force_authenticate(user=self.user)
        remind_time = timezone.now() - timedelta(hours=1)
        data = {"title": "Past Reminder", "remind_at": remind_time.isoformat()}
        url = reverse("reminder_list_create")
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("remind_at", response.data)

    def test_create_reminder_invalid_task_fails(self):
        self.client.force_authenticate(user=self.user)
        remind_time = timezone.now() + timedelta(hours=5)
        data = {"title": "Invalid Task Reminder", "remind_at": remind_time.isoformat(), "task": str(self.other_task.id)}
        url = reverse("reminder_list_create")
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("task", response.data)

    def test_list_reminders_filters(self):
        self.client.force_authenticate(user=self.user)
        rem1 = Reminder.objects.create(
            user=self.user,
            title="Rem 1",
            remind_at=timezone.now() + timedelta(hours=2),
            status="pending",
            task=self.task,
        )
        rem2 = Reminder.objects.create(
            user=self.user, title="Rem 2", remind_at=timezone.now() + timedelta(hours=3), status="sent"
        )
        Reminder.objects.create(user=self.other_user, title="Other Rem", remind_at=timezone.now() + timedelta(hours=4))

        url = reverse("reminder_list_create")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

        response_status = self.client.get(url + "?status=sent")
        self.assertEqual(len(response_status.data), 1)
        self.assertEqual(response_status.data[0]["title"], "Rem 2")

        response_task = self.client.get(url + f"?task={self.task.id}")
        self.assertEqual(len(response_task.data), 1)
        self.assertEqual(response_task.data[0]["title"], "Rem 1")

    def test_detail_update_delete_reminder_success(self):
        self.client.force_authenticate(user=self.user)
        reminder = Reminder.objects.create(
            user=self.user, title="Target Reminder", remind_at=timezone.now() + timedelta(hours=2)
        )

        url_detail = reverse("reminder_detail", kwargs={"pk": reminder.id})
        response = self.client.get(url_detail)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "Target Reminder")

        url_update = reverse("reminder_detail", kwargs={"pk": reminder.id})
        response_update = self.client.patch(url_update, {"title": "Updated Title"})
        self.assertEqual(response_update.status_code, status.HTTP_200_OK)
        self.assertEqual(response_update.data["title"], "Updated Title")

        url_delete = reverse("reminder_detail", kwargs={"pk": reminder.id})
        response_delete = self.client.delete(url_delete)
        self.assertEqual(response_delete.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Reminder.objects.filter(id=reminder.id).exists())

    def test_unauthorized_reminder_access_blocked(self):
        self.client.force_authenticate(user=self.user)
        other_reminder = Reminder.objects.create(
            user=self.other_user, title="Other Reminder", remind_at=timezone.now() + timedelta(hours=2)
        )

        url_detail = reverse("reminder_detail", kwargs={"pk": other_reminder.id})
        response = self.client.get(url_detail)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        url_update = reverse("reminder_detail", kwargs={"pk": other_reminder.id})
        response_update = self.client.patch(url_update, {"title": "Hack title"})
        self.assertEqual(response_update.status_code, status.HTTP_404_NOT_FOUND)

        url_delete = reverse("reminder_detail", kwargs={"pk": other_reminder.id})
        response_delete = self.client.delete(url_delete)
        self.assertEqual(response_delete.status_code, status.HTTP_404_NOT_FOUND)


from datetime import datetime
from zoneinfo import ZoneInfo

from accounts.models import UserProfile
from reminders.models import RecurrenceRule
from reminders.services import calculate_next_occurrence, snooze_reminder, trigger_reminder_occurrence


class RecurringReminderServicesTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="recuruser",
            email="recuruser@example.com",
            password="testpassword123",  # nosec
        )
        self.profile = UserProfile.objects.create(user=self.user, timezone="Asia/Tashkent")
        # Create a task for offsets
        self.task = Task.objects.create(user=self.user, title="Shed Task", due_at=timezone.now() + timedelta(days=2))

    def test_daily_recurrence_calculation(self):
        # Daily interval = 2
        rule = RecurrenceRule.objects.create(user=self.user, recurrence_type=RecurrenceType.DAILY, interval=2)
        # Tashkent time UTC+5. Let's make an aware datetime.
        start_time = datetime(2026, 8, 14, 21, 0, 0, tzinfo=ZoneInfo("Asia/Tashkent"))
        reminder = Reminder.objects.create(
            user=self.user,
            title="Daily Recur",
            remind_at=start_time,
            recurrence_rule=rule,
            recurrence_type=RecurrenceType.DAILY,
        )

        # Calculate next occurrence after start_time
        next_time = calculate_next_occurrence(rule, start_time)
        expected_next = datetime(2026, 8, 16, 21, 0, 0, tzinfo=ZoneInfo("Asia/Tashkent"))
        self.assertEqual(next_time.astimezone(ZoneInfo("Asia/Tashkent")), expected_next)

    def test_weekly_recurrence_calculation(self):
        # Mon=0, Wed=2, Fri=4
        # Let's say we repeat every week (interval=1) on Mon, Wed, Fri
        rule = RecurrenceRule.objects.create(
            user=self.user, recurrence_type=RecurrenceType.WEEKLY, interval=1, days_of_week="0,2,4"
        )
        # 2026-08-14 is a Friday (4 in python weekday).
        start_time = datetime(2026, 8, 14, 9, 0, 0, tzinfo=ZoneInfo("Asia/Tashkent"))  # Friday
        reminder = Reminder.objects.create(
            user=self.user,
            title="Weekly Recur",
            remind_at=start_time,
            recurrence_rule=rule,
            recurrence_type=RecurrenceType.WEEKLY,
        )

        # Next occurrence should be Monday 2026-08-17
        next_time = calculate_next_occurrence(rule, start_time)
        expected_next = datetime(2026, 8, 17, 9, 0, 0, tzinfo=ZoneInfo("Asia/Tashkent"))
        self.assertEqual(next_time.astimezone(ZoneInfo("Asia/Tashkent")), expected_next)

        # Next after Monday should be Wednesday 2026-08-19
        next_next_time = calculate_next_occurrence(rule, expected_next)
        expected_next_next = datetime(2026, 8, 19, 9, 0, 0, tzinfo=ZoneInfo("Asia/Tashkent"))
        self.assertEqual(next_next_time.astimezone(ZoneInfo("Asia/Tashkent")), expected_next_next)

    def test_monthly_recurrence_calculation(self):
        # Monthly on the 31st of the month, interval=1
        rule = RecurrenceRule.objects.create(
            user=self.user, recurrence_type=RecurrenceType.MONTHLY, interval=1, day_of_month=31
        )
        # Start time Jan 31st
        start_time = datetime(2026, 1, 31, 10, 0, 0, tzinfo=ZoneInfo("Asia/Tashkent"))
        reminder = Reminder.objects.create(
            user=self.user,
            title="Monthly Recur",
            remind_at=start_time,
            recurrence_rule=rule,
            recurrence_type=RecurrenceType.MONTHLY,
        )

        # Next should be Feb 28th (non-leap year, 29th if leap)
        # 2026 is non-leap year, so last day of Feb is 28
        next_time = calculate_next_occurrence(rule, start_time)
        expected_next = datetime(2026, 2, 28, 10, 0, 0, tzinfo=ZoneInfo("Asia/Tashkent"))
        self.assertEqual(next_time.astimezone(ZoneInfo("Asia/Tashkent")), expected_next)

        # After Feb 28th, next is March 31st
        next_next = calculate_next_occurrence(rule, next_time)
        expected_next_next = datetime(2026, 3, 31, 10, 0, 0, tzinfo=ZoneInfo("Asia/Tashkent"))
        self.assertEqual(next_next.astimezone(ZoneInfo("Asia/Tashkent")), expected_next_next)

    def test_recurrence_end_datetime(self):
        # Daily interval = 1, end_datetime = 2026-08-16
        end_time = datetime(2026, 8, 16, 23, 59, 59, tzinfo=ZoneInfo("Asia/Tashkent"))
        rule = RecurrenceRule.objects.create(
            user=self.user, recurrence_type=RecurrenceType.DAILY, interval=1, end_datetime=end_time
        )
        start_time = datetime(2026, 8, 15, 21, 0, 0, tzinfo=ZoneInfo("Asia/Tashkent"))
        reminder = Reminder.objects.create(
            user=self.user,
            title="End test",
            remind_at=start_time,
            recurrence_rule=rule,
            recurrence_type=RecurrenceType.DAILY,
        )
        # Next is 2026-08-16 21:00 (allowed)
        next_time = calculate_next_occurrence(rule, start_time)
        self.assertIsNotNone(next_time)

        # Next after 2026-08-16 21:00 is 2026-08-17 21:00 (blocked by end_datetime)
        next_next = calculate_next_occurrence(rule, next_time)
        self.assertIsNone(next_next)

    def test_recurrence_end_count(self):
        # end_count = 2
        rule = RecurrenceRule.objects.create(
            user=self.user, recurrence_type=RecurrenceType.DAILY, interval=1, end_count=2
        )
        start_time = timezone.now() + timedelta(days=1)
        r1 = Reminder.objects.create(
            user=self.user,
            title="Count 1",
            remind_at=start_time,
            recurrence_rule=rule,
            recurrence_type=RecurrenceType.DAILY,
        )

        # We simulate the first trigger/completion
        r2 = trigger_reminder_occurrence(r1)
        self.assertIsNotNone(r2)
        self.assertEqual(Reminder.objects.filter(recurrence_rule=rule).count(), 2)

        # Trigger second one, should not schedule third one because limit is 2
        r3 = trigger_reminder_occurrence(r2)
        self.assertIsNone(r3)
        self.assertEqual(Reminder.objects.filter(recurrence_rule=rule).count(), 2)

    def test_pre_reminder_offset_auto_sync(self):
        offset = timedelta(minutes=30)
        reminder = Reminder.objects.create(
            user=self.user,
            title="Offset Reminder",
            task=self.task,
            pre_reminder_offset=offset,
            remind_at=self.task.due_at - offset,
        )

        # Now, change task due_at
        new_due = self.task.due_at + timedelta(hours=2)
        self.task.due_at = new_due
        self.task.save()

        # Reload reminder and check it automatically synced
        reminder.refresh_from_db()
        self.assertEqual(reminder.remind_at, new_due - offset)

    def test_snooze_reminder_service(self):
        start_time = timezone.now() + timedelta(hours=1)
        reminder = Reminder.objects.create(user=self.user, title="Snoozable", remind_at=start_time)
        snooze_reminder(reminder, 10)
        self.assertEqual(reminder.status, ReminderStatus.SNOOZED)
        self.assertEqual(reminder.snooze_count, 1)
        self.assertTrue(reminder.remind_at > timezone.now() + timedelta(minutes=9))


class RecurringReminderAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="apiuser",
            email="apiuser@example.com",
            password="testpassword123",  # nosec
        )
        self.profile = UserProfile.objects.create(user=self.user, timezone="UTC")
        self.task = Task.objects.create(user=self.user, title="My Task", due_at=timezone.now() + timedelta(days=2))

    def test_create_reminder_with_recurrence_rule(self):
        self.client.force_authenticate(user=self.user)
        data = {
            "title": "API Recur",
            "recurrence_type": "weekly",
            "recurrence_rule": {"recurrence_type": "weekly", "interval": 2, "days_of_week": "1,4"},
            "remind_at": (timezone.now() + timedelta(hours=5)).isoformat(),
        }
        url = reverse("reminder_list_create")
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["recurrence_type"], "weekly")
        self.assertIsNotNone(response.data["recurrence_rule"])
        self.assertEqual(response.data["recurrence_rule"]["interval"], 2)
        self.assertEqual(response.data["recurrence_rule"]["days_of_week"], "1,4")

    def test_create_reminder_with_offset(self):
        self.client.force_authenticate(user=self.user)
        data = {"title": "API Offset", "task": str(self.task.id), "pre_reminder_offset": "00:15:00"}
        url = reverse("reminder_list_create")
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        # Check automatic calculation of remind_at
        expected_remind = self.task.due_at - timedelta(minutes=15)
        remind_at = timezone.datetime.fromisoformat(response.data["remind_at"].replace("Z", "+00:00"))
        self.assertAlmostEqual(remind_at.timestamp(), expected_remind.timestamp(), delta=1)

    def test_clearing_recurrence_only_detaches_current_reminder(self):
        self.client.force_authenticate(user=self.user)
        rule = RecurrenceRule.objects.create(user=self.user, recurrence_type=RecurrenceType.DAILY)
        history = Reminder.objects.create(
            user=self.user, title="History", remind_at=timezone.now() - timedelta(days=1),
            recurrence_rule=rule, recurrence_type=RecurrenceType.DAILY, status=ReminderStatus.SENT,
        )
        reminder = Reminder.objects.create(
            user=self.user, title="Next", remind_at=timezone.now() + timedelta(hours=1),
            recurrence_rule=rule, recurrence_type=RecurrenceType.DAILY,
        )
        url = reverse("reminder_detail", kwargs={"pk": reminder.pk})
        response = self.client.patch(url, {"recurrence_rule": None}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        reminder.refresh_from_db()
        history.refresh_from_db()
        self.assertIsNone(reminder.recurrence_rule_id)
        self.assertEqual(reminder.recurrence_type, RecurrenceType.ONE_TIME)
        self.assertEqual(history.recurrence_rule_id, rule.pk)

    def test_snooze_api(self):
        self.client.force_authenticate(user=self.user)
        reminder = Reminder.objects.create(
            user=self.user, title="API Snooze Target", remind_at=timezone.now() + timedelta(hours=1)
        )
        url = reverse("reminder_snooze", kwargs={"pk": reminder.id})
        response = self.client.post(url, {"duration_minutes": 20}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "snoozed")
        self.assertEqual(response.data["snooze_count"], 1)

    def test_complete_api_recurring(self):
        self.client.force_authenticate(user=self.user)
        rule = RecurrenceRule.objects.create(user=self.user, recurrence_type=RecurrenceType.DAILY, interval=1)
        reminder = Reminder.objects.create(
            user=self.user,
            title="Recurring API Target",
            remind_at=timezone.now() + timedelta(hours=1),
            recurrence_rule=rule,
            recurrence_type=RecurrenceType.DAILY,
        )
        url = reverse("reminder_complete", kwargs={"pk": reminder.id})
        response = self.client.post(url, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should return both completed current, and pending next
        self.assertEqual(response.data["current"]["status"], "sent")
        self.assertIsNotNone(response.data["next"])
        self.assertEqual(response.data["next"]["status"], "pending")


from unittest import mock

from notifications.models import Notification
from notifications.services import create_notification_for_reminder
from reminders.tasks import process_due_reminders


class BackgroundSchedulerTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="scheduleruser",
            email="scheduleruser@example.com",
            password="testpassword123",  # nosec
        )
        self.profile = UserProfile.objects.create(user=self.user, timezone="Asia/Tashkent")

    def test_process_due_reminders_one_time_success(self):
        # Create a pending one-time reminder in the past (e.g. 5 minutes ago)
        remind_time = timezone.now() - timedelta(minutes=5)
        reminder = Reminder.objects.create(
            user=self.user,
            title="One-Time Due",
            remind_at=remind_time,
            recurrence_type=RecurrenceType.ONE_TIME,
            status=ReminderStatus.PENDING,
        )

        result = process_due_reminders()
        self.assertEqual(result["processed_count"], 1)
        self.assertEqual(result["missed_count"], 0)

        reminder.refresh_from_db()
        self.assertEqual(reminder.status, ReminderStatus.SENT)

    def test_process_due_reminders_future_ignored(self):
        # Create a pending one-time reminder in the future (e.g. 30 minutes)
        remind_time = timezone.now() + timedelta(minutes=30)
        reminder = Reminder.objects.create(
            user=self.user, title="Future Reminder", remind_at=remind_time, status=ReminderStatus.PENDING
        )

        result = process_due_reminders()
        self.assertEqual(result["processed_count"], 0)
        self.assertEqual(result["missed_count"], 0)

        reminder.refresh_from_db()
        self.assertEqual(reminder.status, ReminderStatus.PENDING)

    def test_process_due_reminders_missed(self):
        # Create a pending reminder too far in the past (e.g. 45 minutes ago)
        remind_time = timezone.now() - timedelta(minutes=45)
        reminder = Reminder.objects.create(
            user=self.user, title="Missed Reminder", remind_at=remind_time, status=ReminderStatus.PENDING
        )

        result = process_due_reminders()
        self.assertEqual(result["processed_count"], 0)
        self.assertEqual(result["missed_count"], 1)

        reminder.refresh_from_db()
        self.assertEqual(reminder.status, ReminderStatus.MISSED)

    def test_process_due_reminders_recurring_success(self):
        # Create a recurring daily reminder in the past (e.g. 5 minutes ago)
        rule = RecurrenceRule.objects.create(user=self.user, recurrence_type=RecurrenceType.DAILY, interval=1)
        remind_time = timezone.now() - timedelta(minutes=5)
        reminder = Reminder.objects.create(
            user=self.user,
            title="Daily Due",
            remind_at=remind_time,
            recurrence_rule=rule,
            recurrence_type=RecurrenceType.DAILY,
            status=ReminderStatus.PENDING,
        )

        result = process_due_reminders()
        self.assertEqual(result["processed_count"], 1)

        reminder.refresh_from_db()
        self.assertEqual(reminder.status, ReminderStatus.SENT)

        # Verify next occurrence spawned
        next_occurrences = Reminder.objects.filter(recurrence_rule=rule, status=ReminderStatus.PENDING)
        self.assertEqual(next_occurrences.count(), 1)
        self.assertAlmostEqual(
            next_occurrences.first().remind_at.timestamp(), (remind_time + timedelta(days=1)).timestamp(), delta=2
        )

    def test_process_due_reminders_recurring_missed(self):
        # Create a recurring daily reminder way in the past (e.g. 45 minutes ago)
        rule = RecurrenceRule.objects.create(user=self.user, recurrence_type=RecurrenceType.DAILY, interval=1)
        remind_time = timezone.now().replace(microsecond=0) - timedelta(minutes=45)
        event = CalendarEvent.objects.create(
            user=self.user, title="Event", start_time=remind_time, end_time=remind_time + timedelta(hours=1)
        )
        habit = Habit.objects.create(user=self.user, title="Daily habit")
        audio = MediaAsset.objects.create(user=self.user, file="media_assets/test.wav")
        reminder = Reminder.objects.create(
            user=self.user,
            title="Daily Way Past Due",
            remind_at=remind_time,
            recurrence_rule=rule,
            recurrence_type=RecurrenceType.DAILY,
            status=ReminderStatus.PENDING,
            calendar_event=event,
            habit=habit,
            audio_file=audio,
        )

        result = process_due_reminders()
        self.assertEqual(result["missed_count"], 1)

        reminder.refresh_from_db()
        self.assertEqual(reminder.status, ReminderStatus.MISSED)

        # Verify next occurrence spawned even though this one was missed
        next_occurrences = Reminder.objects.filter(recurrence_rule=rule, status=ReminderStatus.PENDING)
        self.assertEqual(next_occurrences.count(), 1)
        next_reminder = next_occurrences.get()
        self.assertEqual(next_reminder.remind_at, remind_time + timedelta(days=1))
        self.assertEqual(next_reminder.calendar_event_id, event.pk)
        self.assertEqual(next_reminder.habit_id, habit.pk)
        self.assertEqual(next_reminder.audio_file_id, audio.pk)

    def test_recurring_task_offset_reminder_is_sent_once(self):
        # Regression: the next occurrence used to snap back to task.due_at - offset and fire every beat.
        offset = timedelta(minutes=30)
        task = Task.objects.create(user=self.user, title="Task", due_at=timezone.now() + offset)
        rule = RecurrenceRule.objects.create(user=self.user, recurrence_type=RecurrenceType.DAILY, interval=1)
        Reminder.objects.create(
            user=self.user, title="Offset Daily", task=task, pre_reminder_offset=offset,
            remind_at=task.due_at - offset, recurrence_rule=rule, recurrence_type=RecurrenceType.DAILY,
        )

        process_due_reminders()
        result = process_due_reminders()

        self.assertEqual(result["processed_count"], 0)
        self.assertEqual(Notification.objects.filter(user=self.user).count(), 1)
        next_reminder = Reminder.objects.get(recurrence_rule=rule, status=ReminderStatus.PENDING)
        self.assertGreater(next_reminder.remind_at, timezone.now())

    def test_one_failing_reminder_does_not_block_others(self):
        due = timezone.now() - timedelta(minutes=1)
        broken = Reminder.objects.create(user=self.user, title="Broken", remind_at=due - timedelta(seconds=1))
        healthy = Reminder.objects.create(user=self.user, title="Healthy", remind_at=due)
        real_create = create_notification_for_reminder

        def fail_for_broken(reminder):
            if reminder.pk == broken.pk:
                raise RuntimeError("boom")
            return real_create(reminder)

        with mock.patch("reminders.tasks.create_notification_for_reminder", side_effect=fail_for_broken):
            result = process_due_reminders()

        self.assertEqual(result["processed_count"], 1)
        broken.refresh_from_db()
        healthy.refresh_from_db()
        self.assertEqual(broken.status, ReminderStatus.PENDING)
        self.assertEqual(healthy.status, ReminderStatus.SENT)
