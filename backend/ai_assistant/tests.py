import datetime
from unittest import mock
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import UserProfile
from ai_assistant.models import AIActionProposal, AIConversation, AIMessage
from ai_assistant.views import _parse_robust_datetime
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
            conversation=self.conv_user1,
            intent="CREATE_REMINDER",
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
            conversation=self.conv_user1,
            intent="CREATE_TASK",
            entities={"title": "Sut sotib olish", "priority": "HIGH"},
        )
        payload = {
            "conversation_id": self.conv_user1.id,
            "proposal_id": proposal.pk,
            "entities": {"title": "Different"},
        }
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
        AIActionProposal.objects.filter(pk=proposal.pk).update(
            created_at=timezone.now() - datetime.timedelta(minutes=16)
        )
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


class AIChatContextTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="ctx", email="ctx@example.com", password="password123")  # nosec
        UserProfile.objects.create(user=self.user, timezone="Asia/Tashkent")
        self.conversation = AIConversation.objects.create(user=self.user)
        start = timezone.now() - datetime.timedelta(hours=1)
        for i in range(12):
            msg = AIMessage.objects.create(
                conversation=self.conversation, sender=AIMessage.SenderType.USER, text=f"msg {i}"
            )
            AIMessage.objects.filter(pk=msg.pk).update(created_at=start + datetime.timedelta(minutes=i))
        self.client.force_authenticate(user=self.user)

    def chat(self, now):
        provider = mock.Mock()
        provider.generate.return_value = (
            '{"intent": "UNKNOWN", "entities": {}, "requires_confirmation": false, "reply": "ok"}'
        )
        with (
            mock.patch("ai_assistant.views.get_ai_provider", return_value=provider),
            mock.patch("django.utils.timezone.now", return_value=now),
        ):
            res = self.client.post(
                "/api/v1/ai/chat/",
                {"message": "yangi xabar", "conversation_id": str(self.conversation.id)},
                format="json",
            )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        prompt = provider.generate.call_args.args[0]
        system_prompt = provider.generate.call_args.kwargs["system_instruction"]
        return prompt, system_prompt

    def test_prompt_uses_user_local_date_after_utc_midnight_gap(self):
        # 21:30 UTC on Dec 10 is already 02:30 on Dec 11 in Tashkent.
        now = datetime.datetime(2026, 12, 10, 21, 30, tzinfo=datetime.UTC)
        _, system_prompt = self.chat(now)
        self.assertIn("Today (Date): 2026-12-11", system_prompt)
        self.assertIn("Current Local DateTime: 2026-12-11 02:30:00", system_prompt)
        self.assertIn("Asia/Tashkent (UTC+05:00)", system_prompt)

    def test_prompt_history_has_latest_messages_once(self):
        prompt, _ = self.chat(timezone.now())
        self.assertIn("msg 11", prompt)
        self.assertNotIn("msg 1\n", prompt)
        self.assertEqual(prompt.count("yangi xabar"), 1)

    def test_naive_time_is_read_in_user_timezone(self):
        parsed = _parse_robust_datetime("2026-12-11T09:00:00", ZoneInfo("Asia/Tashkent"))
        self.assertEqual(parsed, datetime.datetime(2026, 12, 11, 4, 0, tzinfo=datetime.UTC))


class AIProviderChoiceTests(TestCase):
    def test_gemini_when_a_key_is_set_otherwise_mock(self):
        from ai_assistant.providers import get_ai_provider

        with override_settings(GEMINI_API_KEY="g"):
            self.assertEqual(type(get_ai_provider()).__name__, "GeminiProvider")
        with override_settings(GEMINI_API_KEY=None):
            self.assertEqual(type(get_ai_provider()).__name__, "MockAIProvider")


class GeminiProviderTests(TestCase):
    def call(self, prompt, system="", response=None):
        from ai_assistant.providers import GeminiProvider

        response = response or mock.Mock(
            status_code=200,
            raise_for_status=lambda: None,
            json=lambda: {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]},
        )
        with mock.patch("ai_assistant.providers.requests.post", return_value=response) as post:
            result = GeminiProvider("k").generate(prompt, system_instruction=system)
        return result, post.call_args.kwargs["json"]

    def test_json_mode_only_when_json_is_requested(self):
        _, plain = self.call("Give a short markdown tip", "Write markdown")
        _, asked = self.call("x", "Always output a JSON object")
        self.assertNotIn("generationConfig", plain)
        self.assertEqual(asked["generationConfig"]["responseMimeType"], "application/json")

    def test_blocked_answer_raises_a_clear_error(self):
        blocked = mock.Mock(
            status_code=200, raise_for_status=lambda: None, json=lambda: {"candidates": [{"finishReason": "SAFETY"}]}
        )
        with self.assertRaisesMessage(ValueError, "SAFETY"):
            self.call("x", response=blocked)

    def test_rate_limit_is_retried_once(self):
        from ai_assistant.providers import GeminiProvider

        limited = mock.Mock(status_code=429)
        good = mock.Mock(
            status_code=200,
            raise_for_status=lambda: None,
            json=lambda: {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]},
        )
        with (
            mock.patch("ai_assistant.providers.requests.post", side_effect=[limited, good]) as post,
            mock.patch("ai_assistant.providers.time.sleep"),
        ):
            self.assertEqual(GeminiProvider("k").generate("x"), "ok")
        self.assertEqual(post.call_count, 2)


class GeminiEmptyAnswerTests(TestCase):
    def test_finished_empty_answer_is_empty_text_not_an_error(self):
        from ai_assistant.providers import GeminiProvider

        empty = mock.Mock(
            status_code=200, raise_for_status=lambda: None, json=lambda: {"candidates": [{"finishReason": "STOP"}]}
        )
        with mock.patch("ai_assistant.providers.requests.post", return_value=empty):
            self.assertEqual(GeminiProvider("k").generate("x"), "")
