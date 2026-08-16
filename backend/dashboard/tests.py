import datetime

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from habits.models import Habit
from reminders.models import Reminder
from tasks.models import Task, TaskPriority

User = get_user_model()


class DashboardAPITests(APITestCase):
    def setUp(self):
        # Users
        self.user1 = User.objects.create_user(username="user1", email="user1@example.com", password="password123")  # nosec
        self.user2 = User.objects.create_user(username="user2", email="user2@example.com", password="password123")  # nosec

        # Mock timezone.now to a fixed UTC time (2026-08-15 12:00:00) to avoid timezone/midnight failures.
        from unittest.mock import patch

        self.mocked_now = datetime.datetime(2026, 8, 15, 12, 0, 0, tzinfo=datetime.UTC)
        self.patcher = patch("django.utils.timezone.now", return_value=self.mocked_now)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)

        # Today date
        self.today = timezone.localdate()
        self.now = timezone.now()

        # Tasks for User 1
        self.task_user1_today = Task.objects.create(
            user=self.user1,
            title="User 1 Today Task",
            due_at=self.now + datetime.timedelta(hours=2),
            priority=TaskPriority.MEDIUM,
        )
        self.task_user1_upcoming = Task.objects.create(
            user=self.user1,
            title="User 1 Upcoming Task",
            due_at=self.now + datetime.timedelta(days=1),
            priority=TaskPriority.MEDIUM,
        )
        self.task_user1_urgent = Task.objects.create(
            user=self.user1, title="User 1 Urgent Task", priority=TaskPriority.URGENT
        )
        self.task_user1_overdue = Task.objects.create(
            user=self.user1,
            title="User 1 Overdue Task",
            due_at=self.now - datetime.timedelta(days=1),
            priority=TaskPriority.LOW,
        )

        # Tasks for User 2
        self.task_user2 = Task.objects.create(
            user=self.user2,
            title="User 2 Task",
            due_at=self.now + datetime.timedelta(hours=2),
            priority=TaskPriority.HIGH,
        )

        # Habits for User 1
        self.habit_user1 = Habit.objects.create(user=self.user1, title="User 1 Habit", recurrence_type="daily")

        # Reminders for User 1
        self.reminder_user1 = Reminder.objects.create(
            user=self.user1, title="User 1 Pending Reminder", remind_at=self.now + datetime.timedelta(hours=2)
        )

    def test_today_dashboard_contains_correct_data(self):
        self.client.force_authenticate(user=self.user1)
        res = self.client.get("/api/v1/dashboard/today/")

        self.assertEqual(res.status_code, status.HTTP_200_OK)

        # Verify tasks today
        tasks_today = res.data["tasks_today"]
        self.assertEqual(len(tasks_today), 1)
        self.assertEqual(tasks_today[0]["title"], "User 1 Today Task")

        # Verify overdue tasks
        overdue_tasks = res.data["overdue_tasks"]
        self.assertEqual(len(overdue_tasks), 1)
        self.assertEqual(overdue_tasks[0]["title"], "User 1 Overdue Task")

        # Verify priority tasks
        priority_tasks = res.data["priority_tasks"]
        self.assertEqual(len(priority_tasks), 1)
        self.assertEqual(priority_tasks[0]["title"], "User 1 Urgent Task")

        # Verify habits today
        habits_today = res.data["habits_today"]
        self.assertEqual(len(habits_today), 1)
        self.assertEqual(habits_today[0]["title"], "User 1 Habit")

        # Verify next reminder
        next_reminder = res.data["next_reminder"]
        self.assertIsNotNone(next_reminder)
        self.assertEqual(next_reminder["title"], "User 1 Pending Reminder")

    def test_upcoming_dashboard_contains_correct_range(self):
        self.client.force_authenticate(user=self.user1)
        res = self.client.get("/api/v1/dashboard/upcoming/")

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        # Task user 1 today is in upcoming range (since due_at is self.now/today)
        self.assertTrue(len(res.data["tasks"]) >= 1)
        self.assertEqual(len(res.data["reminders"]), 1)
        self.assertEqual(res.data["reminders"][0]["title"], "User 1 Pending Reminder")

    def test_dashboard_user_isolation(self):
        # Logged in as User 2
        self.client.force_authenticate(user=self.user2)
        res = self.client.get("/api/v1/dashboard/today/")

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        # Should not see User 1's tasks, reminders, habits
        self.assertEqual(len(res.data["tasks_today"]), 1)
        self.assertEqual(res.data["tasks_today"][0]["title"], "User 2 Task")
        self.assertEqual(len(res.data["overdue_tasks"]), 0)
        self.assertEqual(len(res.data["priority_tasks"]), 1)
        self.assertEqual(len(res.data["habits_today"]), 0)
        self.assertIsNone(res.data["next_reminder"])
