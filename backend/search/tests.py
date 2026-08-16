import datetime

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from notes.models import Note
from reminders.models import Reminder
from tasks.models import Task, TaskPriority

User = get_user_model()


class GlobalSearchAPITests(APITestCase):
    def setUp(self):
        # Users
        self.user1 = User.objects.create_user(username="searchuser1", email="s1@example.com", password="password123")  # nosec
        self.user2 = User.objects.create_user(username="searchuser2", email="s2@example.com", password="password123")  # nosec

        # Today date
        self.now = timezone.now()

        # User 1 tasks
        self.task1 = Task.objects.create(
            user=self.user1,
            title="Sut sotib olish",
            description="Do'kondan 2 litr sut va qatiq sotib olish",
            priority=TaskPriority.HIGH,
            due_at=self.now,
        )
        self.task2 = Task.objects.create(
            user=self.user1,
            title="Kitob o'qish",
            description="Badiiy kitoblardan 30 sahifa",
            priority=TaskPriority.LOW,
            due_at=self.now + datetime.timedelta(days=2),
        )

        # User 1 reminders
        self.rem1 = Reminder.objects.create(
            user=self.user1,
            title="Sut eslatmasi",
            description="Signal vaqti kelganda sutni tekshir",
            remind_at=self.now,
        )

        # User 1 notes
        self.note1 = Note.objects.create(
            user=self.user1, title="Ish rejalari", content="Bu yerda asosiy haftalik ish rejalari yozilgan sut do'koni"
        )

        # User 2 objects (for isolation check)
        self.task_u2 = Task.objects.create(user=self.user2, title="Sut sotib olish User 2", due_at=self.now)

    def test_global_search_returns_grouped_results(self):
        self.client.force_authenticate(user=self.user1)
        res = self.client.get("/api/v1/search/", {"q": "Sut"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        # Should match searchuser1's task1 (title "Sut..."), rem1 (title "Sut..."), and note1 (content "...sut...")
        # Should NOT match user2's task
        self.assertEqual(len(res.data), 3)

        # Verify results types
        types = [item["type"] for item in res.data]
        self.assertIn("task", types)
        self.assertIn("reminder", types)
        self.assertIn("note", types)

        for item in res.data:
            self.assertNotEqual(item["id"], str(self.task_u2.id))

    def test_search_relevance_ranking(self):
        self.client.force_authenticate(user=self.user1)
        # Search query matching "Sut"
        # task1 has title: "Sut sotib olish" (title contains "Sut", score = 5)
        # rem1 has title: "Sut eslatmasi" (title contains "Sut", score = 5)
        # note1 has content: "...sut..." (title doesn't contain "Sut", score = 2)
        res = self.client.get("/api/v1/search/", {"q": "Sut"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        # First item in result should be one of the title matches (score >= 5), note1 should be last (score = 2)
        self.assertTrue(res.data[0]["score"] >= 5)
        self.assertTrue(res.data[2]["score"] == 2)
        self.assertTrue(res.data[0]["score"] > res.data[2]["score"])

    def test_search_advanced_filters_by_type(self):
        self.client.force_authenticate(user=self.user1)
        res = self.client.get("/api/v1/search/", {"q": "Sut", "type": "tasks"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        # Only task1 should be returned
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]["type"], "task")
        self.assertEqual(res.data[0]["id"], str(self.task1.id))

    def test_search_advanced_filters_task_priority(self):
        self.client.force_authenticate(user=self.user1)
        # Filter matching high priority tasks
        res = self.client.get("/api/v1/search/", {"q": "Sut", "type": "tasks", "priority": "high"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 1)

        # Filter matching low priority tasks
        res = self.client.get("/api/v1/search/", {"q": "Sut", "type": "tasks", "priority": "low"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 0)

    def test_search_user_isolation(self):
        # Authenticated as User 2
        self.client.force_authenticate(user=self.user2)
        res = self.client.get("/api/v1/search/", {"q": "Sut"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        # Should only match User 2's task
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]["id"], str(self.task_u2.id))
