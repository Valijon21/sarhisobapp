import datetime
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from common.local_time import user_localdate
from habits.models import Habit, HabitCompletion
from habits.services import record_habit_completion, remove_habit_completion
from reminders.models import Reminder

User = get_user_model()


class HabitModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="password123")  # nosec

    def test_create_habit(self):
        habit = Habit.objects.create(user=self.user, title="Drink Water", recurrence_type="daily")
        self.assertEqual(habit.title, "Drink Water")
        self.assertEqual(habit.streak_count, 0)
        self.assertIn("Drink Water", str(habit))

    def test_completion_unique_constraint(self):
        habit = Habit.objects.create(user=self.user, title="Read Book")
        HabitCompletion.objects.create(habit=habit, completed_date=datetime.date.today())
        with self.assertRaises(IntegrityError):
            HabitCompletion.objects.create(habit=habit, completed_date=datetime.date.today())


class HabitServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="password123")  # nosec
        self.habit = Habit.objects.create(user=self.user, title="Workout", recurrence_type="daily")
        self.today = user_localdate(self.user)
        self.yesterday = self.today - datetime.timedelta(days=1)
        self.two_days_ago = self.today - datetime.timedelta(days=2)

    def test_daily_streak_calculation(self):
        # 1. Complete today -> streak should be 1
        record_habit_completion(self.habit, self.today)
        self.habit.refresh_from_db()
        self.assertEqual(self.habit.streak_count, 1)

        # 2. Complete yesterday -> streak should be 2
        record_habit_completion(self.habit, self.yesterday)
        self.habit.refresh_from_db()
        self.assertEqual(self.habit.streak_count, 2)

        # 3. Complete two days ago -> streak should be 3
        record_habit_completion(self.habit, self.two_days_ago)
        self.habit.refresh_from_db()
        self.assertEqual(self.habit.streak_count, 3)

        # 4. Remove yesterday completion -> breaks streak
        remove_habit_completion(self.habit, self.yesterday)
        self.habit.refresh_from_db()
        self.assertEqual(self.habit.streak_count, 1)

    def test_weekly_streak_calculation(self):
        weekly_habit = Habit.objects.create(user=self.user, title="Clean Room", recurrence_type="weekly")

        # Complete this week
        record_habit_completion(weekly_habit, self.today)
        weekly_habit.refresh_from_db()
        self.assertEqual(weekly_habit.streak_count, 1)

        # Complete last week
        last_week = self.today - datetime.timedelta(weeks=1)
        record_habit_completion(weekly_habit, last_week)
        weekly_habit.refresh_from_db()
        self.assertEqual(weekly_habit.streak_count, 2)

    @patch("django.utils.timezone.now", return_value=datetime.datetime(2026, 1, 2, 21, tzinfo=datetime.UTC))
    def test_streak_follows_the_users_local_date(self, _now):
        # 21:00 UTC on Jan 2 is already 02:00 on Jan 3 in Tashkent: all of Jan 2 was skipped.
        record_habit_completion(self.habit, datetime.date(2026, 1, 1))
        self.habit.refresh_from_db()
        self.assertEqual(self.habit.streak_count, 0)

        record_habit_completion(self.habit, datetime.date(2026, 1, 2))
        self.habit.refresh_from_db()
        self.assertEqual(self.habit.streak_count, 2)


class HabitAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="password123")  # nosec
        self.client.force_authenticate(user=self.user)
        self.habit = Habit.objects.create(user=self.user, title="Study Vue")

    def test_complete_habit_endpoint(self):
        res = self.client.post(f"/api/v1/habits/{self.habit.id}/complete/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data["completed_today"])

    def test_uncomplete_habit_endpoint(self):
        self.client.post(f"/api/v1/habits/{self.habit.id}/complete/")
        res = self.client.post(f"/api/v1/habits/{self.habit.id}/uncomplete/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertFalse(res.data["completed_today"])

    def test_list_hides_a_streak_once_a_day_is_skipped(self):
        today = user_localdate(self.user)
        alive = Habit.objects.create(user=self.user, title="Alive", streak_count=2)
        HabitCompletion.objects.create(habit=alive, completed_date=today - datetime.timedelta(days=1))
        # Saved while the streak was alive; nothing recalculates it after the user stops.
        Habit.objects.filter(pk=self.habit.pk).update(streak_count=5)
        HabitCompletion.objects.create(habit=self.habit, completed_date=today - datetime.timedelta(days=2))

        streaks = {habit["title"]: habit["streak_count"] for habit in self.client.get("/api/v1/habits/").data}
        self.assertEqual(streaks, {"Alive": 2, "Study Vue": 0})

    def test_habit_reminders_link(self):
        reminder = Reminder.objects.create(
            user=self.user, habit=self.habit, title="Drink Water Reminder", remind_at=timezone.now()
        )
        self.assertEqual(reminder.habit, self.habit)
