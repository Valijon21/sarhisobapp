import datetime

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from ai_assistant.models import AIActionProposal, AIConversation, AIMessage
from reminders.models import Reminder
from tasks.models import Task

User = get_user_model()


class AIAssistantAPITests(APITestCase):
    def setUp(self):
        # Users
        self.user1 = User.objects.create_user(username="user1", email="user1@example.com", password="password123")  # nosec
        self.user2 = User.objects.create_user(username="user2", email="user2@example.com", password="password123")  # nosec

        # Conversational state
        self.conv_user1 = AIConversation.objects.create(user=self.user1)
        self.conv_user2 = AIConversation.objects.create(user=self.user2)

    def test_chat_creates_new_conversation_and_saves_messages(self):
        self.client.force_authenticate(user=self.user1)
        # Without conversation_id
        res = self.client.post("/api/v1/ai/chat/", {"message": "Bugun rejam qanday?"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        conv_id = res.data["conversation_id"]
        self.assertTrue(AIConversation.objects.filter(id=conv_id, user=self.user1).exists())

        # Verify messages logged
        messages = AIMessage.objects.filter(conversation_id=conv_id)
        self.assertEqual(len(messages), 2)  # User prompt + Assistant reply
        self.assertEqual(messages[0].sender, AIMessage.SenderType.USER)
        self.assertEqual(messages[0].text, "Bugun rejam qanday?")
        self.assertEqual(messages[1].sender, AIMessage.SenderType.ASSISTANT)

    def test_chat_intent_extraction_requires_confirmation(self):
        self.client.force_authenticate(user=self.user1)
        # "eslat" triggers CREATE_REMINDER intent in MockAIProvider
        res = self.client.post(
            "/api/v1/ai/chat/",
            {
                "message": "Ertaga soat 10 da dori ichishni eslat title=Dori_ichish",
                "conversation_id": self.conv_user1.id,
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data["requires_confirmation"])
        self.assertEqual(res.data["pending_action"]["intent"], "CREATE_REMINDER")
        self.assertEqual(res.data["pending_action"]["entities"]["title"], "Dori ichish")

        # Verify no reminder is created in the DB yet!
        self.assertEqual(Reminder.objects.filter(user=self.user1).count(), 0)

    def test_confirmation_lifecycle_creates_reminder(self):
        self.client.force_authenticate(user=self.user1)
        remind_at = timezone.now() + datetime.timedelta(days=1)

        proposal = AIActionProposal.objects.create(
            conversation=self.conv_user1, intent="CREATE_REMINDER",
            entities={"title": "Ertangi majlis", "remind_at": remind_at.isoformat()},
        )
        res = self.client.post(
            "/api/v1/ai/confirm/",
            {"conversation_id": self.conv_user1.id, "proposal_id": proposal.pk},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        # Verify database model was created
        self.assertEqual(Reminder.objects.filter(user=self.user1).count(), 1)
        reminder = Reminder.objects.get(user=self.user1)
        self.assertEqual(reminder.title, "Ertangi majlis")

    def test_confirmation_lifecycle_creates_task(self):
        self.client.force_authenticate(user=self.user1)

        proposal = AIActionProposal.objects.create(
            conversation=self.conv_user1, intent="CREATE_TASK",
            entities={"title": "Sut sotib olish", "priority": "HIGH"},
        )
        payload = {"conversation_id": self.conv_user1.id, "proposal_id": proposal.pk, "entities": {"title": "Different"}}
        res = self.client.post("/api/v1/ai/confirm/", payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        replay = self.client.post("/api/v1/ai/confirm/", payload, format="json")
        self.assertEqual(replay.data, res.data)

        # Verify database task created
        self.assertEqual(Task.objects.filter(user=self.user1).count(), 1)
        task = Task.objects.get(user=self.user1)
        self.assertEqual(task.title, "Sut sotib olish")

    def test_confirmation_user_isolation(self):
        # Authenticated as User 2
        self.client.force_authenticate(user=self.user2)
        # Attempt to confirm using User 1's conversation id
        res = self.client.post(
            "/api/v1/ai/confirm/",
            {"conversation_id": self.conv_user1.id, "intent": "CREATE_TASK", "entities": {"title": "Hack"}},
            format="json",
        )
        # Should return 404 since conv_user1 is owned by User 1
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(Task.objects.filter(user=self.user1).count(), 0)

    def test_expired_proposal_does_not_create_task(self):
        self.client.force_authenticate(user=self.user1)
        proposal = AIActionProposal.objects.create(
            conversation=self.conv_user1, intent="CREATE_TASK", entities={"title": "Expired"}
        )
        AIActionProposal.objects.filter(pk=proposal.pk).update(created_at=timezone.now() - datetime.timedelta(minutes=16))
        response = self.client.post(
            "/api/v1/ai/confirm/", {"conversation_id": self.conv_user1.pk, "proposal_id": proposal.pk}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_410_GONE)
        self.assertFalse(Task.objects.filter(user=self.user1).exists())

    def test_conversation_list_detail_lifecycle(self):
        self.client.force_authenticate(user=self.user1)

        # 1. List conversations (should contain conv_user1)
        res = self.client.get("/api/v1/ai/conversations/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]["id"], str(self.conv_user1.id))
        self.assertEqual(res.data[0]["title"], "Yangi suhbat")

        # 2. Add a message to conv_user1 and check title
        AIMessage.objects.create(
            conversation=self.conv_user1,
            sender=AIMessage.SenderType.USER,
            text="Bugun sut sotib olishim kerak",
        )
        res = self.client.get("/api/v1/ai/conversations/")
        self.assertEqual(res.data[0]["title"], "Bugun sut sotib olishim kerak...")

        # 3. Create a new conversation session
        res = self.client.post("/api/v1/ai/conversations/")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        new_conv_id = res.data["id"]

        # List should now have 2 conversations
        res = self.client.get("/api/v1/ai/conversations/")
        self.assertEqual(len(res.data), 2)

        # 4. Get messages of the new empty conversation
        res = self.client.get(f"/api/v1/ai/conversations/{new_conv_id}/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 0)

        # Get messages of conv_user1 (should have 1 user message)
        res = self.client.get(f"/api/v1/ai/conversations/{self.conv_user1.id}/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]["text"], "Bugun sut sotib olishim kerak")

        # 5. Delete a conversation
        res = self.client.delete(f"/api/v1/ai/conversations/{new_conv_id}/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        # List should have 1 conversation again
        res = self.client.get("/api/v1/ai/conversations/")
        self.assertEqual(len(res.data), 1)
