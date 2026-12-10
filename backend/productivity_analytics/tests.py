import datetime
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.utils import timezone
from accounts.models import UserProfile
from productivity_analytics.services import get_productivity_stats
from rest_framework import status
from rest_framework.test import APITestCase

from habits.models import Habit, HabitCompletion, RecurrenceType
from reminders.models import Reminder, ReminderStatus
from tasks.models import Task, TaskStatus

User = get_user_model()


class ProductivityAnalyticsAPITests(APITestCase):
    def setUp(self):
        # Users
        self.user1 = User.objects.create_user(username="statuser1", email="stat1@example.com", password="password123")  # nosec
        self.user2 = User.objects.create_user(username="statuser2", email="stat2@example.com", password="password123")  # nosec

        self.now = timezone.now()

        # User 1 Tasks
        self.task1 = Task.objects.create(
            user=self.user1, title="Task 1", status=TaskStatus.COMPLETED, due_at=self.now - datetime.timedelta(hours=2)
        )
        self.task2 = Task.objects.create(
            user=self.user1, title="Task 2", status=TaskStatus.PENDING, due_at=self.now + datetime.timedelta(days=2)
        )
        self.task_overdue = Task.objects.create(
            user=self.user1,
            title="Overdue Task",
            status=TaskStatus.PENDING,
            due_at=self.now - datetime.timedelta(days=1),
        )

        # User 1 Reminders
        self.rem1 = Reminder.objects.create(
            user=self.user1,
            title="Reminder 1",
            status=ReminderStatus.SENT,
            remind_at=self.now - datetime.timedelta(hours=1),
        )
        self.rem2 = Reminder.objects.create(
            user=self.user1,
            title="Reminder 2",
            status=ReminderStatus.MISSED,
            remind_at=self.now - datetime.timedelta(hours=2),
        )

        # User 1 Habits
        self.habit1 = Habit.objects.create(
            user=self.user1, title="Habit 1", recurrence_type=RecurrenceType.DAILY, streak_count=5
        )
        # Habit completions today and yesterday
        HabitCompletion.objects.create(habit=self.habit1, completed_date=self.now.date())
        HabitCompletion.objects.create(habit=self.habit1, completed_date=(self.now - datetime.timedelta(days=1)).date())

        # User 2 objects (for isolation checks)
        self.task_u2 = Task.objects.create(
            user=self.user2, title="User 2 Task", status=TaskStatus.COMPLETED, due_at=self.now
        )

    def test_analytics_productivity_metrics_calculation(self):
        self.client.force_authenticate(user=self.user1)
        res = self.client.get("/api/v1/analytics/stats/", {"range": "week"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        data = res.data
        # Tasks checks
        self.assertEqual(data["tasks"]["total"], 3)  # task1, task2, task_overdue
        self.assertEqual(data["tasks"]["completed"], 1)
        self.assertEqual(data["tasks"]["overdue"], 1)
        self.assertEqual(data["tasks"]["completion_rate"], 33.3)

        # Reminders checks
        self.assertEqual(data["reminders"]["triggered_total"], 2)  # sent + missed
        self.assertEqual(data["reminders"]["missed"], 1)
        self.assertEqual(data["reminders"]["miss_rate"], 50.0)

        # Habits checks
        self.assertEqual(data["habits"]["active_count"], 1)
        self.assertEqual(data["habits"]["completions_in_range"], 2)
        # possible completions in range (7 days * 1 habit = 7)
        # rate = 2 / 7 = 28.6%
        self.assertEqual(data["habits"]["compliance_rate"], 28.6)
        self.assertEqual(len(data["habits"]["streaks"]), 1)
        self.assertEqual(data["habits"]["streaks"][0]["streak_count"], 5)

        # Daily history length
        self.assertEqual(len(data["daily_history"]), 7)

    def test_analytics_reports_range_month(self):
        self.client.force_authenticate(user=self.user1)
        res = self.client.get("/api/v1/analytics/stats/", {"range": "month"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        data = res.data
        self.assertEqual(data["range_type"], "month")
        # 30 days history logs
        self.assertEqual(len(data["daily_history"]), 30)

    def test_report_uses_local_midnight_and_filters_the_selected_window(self):
        UserProfile.objects.update_or_create(user=self.user1, defaults={"timezone": "Asia/Tashkent"})
        now = datetime.datetime(2026, 12, 9, 20, 30, tzinfo=datetime.timezone.utc)
        Task.objects.filter(user=self.user1).update(created_at=now - datetime.timedelta(days=35))
        Task.objects.filter(pk=self.task1.pk).update(created_at=now, updated_at=now)

        with patch("productivity_analytics.services.timezone.now", return_value=now):
            report = get_productivity_stats(self.user1, "month")

        self.assertEqual(report["tasks"]["total"], 1)
        self.assertEqual(report["daily_history"][-1]["date"], "2026-12-10")
        self.assertEqual(report["daily_history"][-1]["completed_tasks"], 1)

    def test_analytics_user_isolation(self):
        # Authenticated as User 2
        self.client.force_authenticate(user=self.user2)
        res = self.client.get("/api/v1/analytics/stats/", {"range": "week"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        data = res.data
        # Should only calculate User 2 data (1 task, 0 reminders, 0 habits)
        self.assertEqual(data["tasks"]["total"], 1)
        self.assertEqual(data["tasks"]["completed"], 1)
        self.assertEqual(data["tasks"]["completion_rate"], 100.0)
        self.assertEqual(data["reminders"]["triggered_total"], 0)
        self.assertEqual(data["habits"]["active_count"], 0)

    def test_analytics_stats_caching(self):
        from django.core.cache import cache

        cache.clear()

        self.client.force_authenticate(user=self.user1)
        res1 = self.client.get("/api/v1/analytics/stats/", {"range": "week"}, format="json")
        self.assertEqual(res1.status_code, status.HTTP_200_OK)

        from common.local_time import user_localdate, user_timezone

        cache_key = f"user_analytics_{self.user1.id}_week_{user_timezone(self.user1)}_{user_localdate(self.user1)}"
        cached_data = cache.get(cache_key)
        self.assertIsNotNone(cached_data)
        self.assertEqual(cached_data["tasks"]["total"], 3)

        # Create new task; view response should be cached (total = 3, not 4)
        Task.objects.create(
            user=self.user1, title="Temp Task for Cache Verification", status=TaskStatus.PENDING, due_at=self.now
        )

        res2 = self.client.get("/api/v1/analytics/stats/", {"range": "week"}, format="json")
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertEqual(res2.data["tasks"]["total"], 3)

        # Clear cache; view should now recompute and return 4
        cache.clear()
        res3 = self.client.get("/api/v1/analytics/stats/", {"range": "week"}, format="json")
        self.assertEqual(res3.status_code, status.HTTP_200_OK)
        self.assertEqual(res3.data["tasks"]["total"], 4)

    def test_ai_insights_endpoint(self):
        self.client.force_authenticate(user=self.user1)
        res = self.client.get("/api/v1/analytics/ai-insights/", {"range": "week"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("insights", res.data)
        self.assertTrue(len(res.data["insights"]) > 0)
