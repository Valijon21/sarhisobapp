import datetime
import json
import logging

from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from ai_assistant.models import AIConversation, AIMessage
from ai_assistant.providers import get_ai_provider
from habits.models import Habit
from reminders.models import Reminder
from tasks.models import Task, TaskPriority, TaskStatus

logger = logging.getLogger("ai_assistant")

SYSTEM_PROMPT = (
    "You are Sarhisob AI, a smart assistant. Analyze user requests to plan, capture, and coordinate tasks/reminders.\n"
    "Always output a JSON object with these keys:\n"
    "1. 'intent': one of ['CREATE_TASK', 'CREATE_REMINDER', 'COMPLETE_TASK', 'RESCHEDULE_TASK', 'LIST_TASKS', 'DAILY_PLAN', 'UNKNOWN']\n"
    "2. 'entities': extracted values (e.g. title, remind_at for CREATE_REMINDER; title, priority for CREATE_TASK; task_id for COMPLETE_TASK; task_id, due_at for RESCHEDULE_TASK; search for LIST_TASKS)\n"
    "3. 'requires_confirmation': boolean (true for database writes: CREATE_TASK, CREATE_REMINDER, COMPLETE_TASK, RESCHEDULE_TASK; false for LIST_TASKS, DAILY_PLAN, UNKNOWN or when parameters are missing)\n"
    "4. 'reply': string response explaining the action, or listing results, in Uzbek.\n"
)


class AIChatView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        message_text = request.data.get("message", "").strip()
        conversation_id = request.data.get("conversation_id")

        if not message_text:
            return Response({"error": "Xabar matni bo'sh bo'lishi mumkin emas."}, status=status.HTTP_400_BAD_REQUEST)

        # Retrieve or create conversation
        if conversation_id:
            try:
                conversation = AIConversation.objects.get(id=conversation_id, user=request.user)
            except (AIConversation.DoesNotExist, ValueError):
                conversation = AIConversation.objects.create(user=request.user)
        else:
            conversation = AIConversation.objects.create(user=request.user)

        # Log user message
        AIMessage.objects.create(conversation=conversation, sender=AIMessage.SenderType.USER, text=message_text)

        # Assemble context history (last 10 messages)
        history_msgs = conversation.messages.all().order_by("created_at")[:10]
        history_context = ""
        for msg in history_msgs:
            history_context += f"{msg.sender.upper()}: {msg.text}\n"

        prompt = f"History:\n{history_context}\nUser: {message_text}\nJSON Output:"

        # Generate response
        provider = get_ai_provider()
        try:
            raw_response = provider.generate(prompt, system_instruction=SYSTEM_PROMPT)
            parsed = json.loads(raw_response)
        except Exception as e:
            # Fallback error recovery
            logger.error(f"Failed to generate / parse AI response: {e}")
            parsed = {
                "intent": "UNKNOWN",
                "entities": {},
                "requires_confirmation": False,
                "reply": "Kechirasiz, buyrug'ingizni tahlil qilishda xatolik yuz berdi. Iltimos, qaytadan urinib ko'ring.",
            }

        intent = parsed.get("intent", "UNKNOWN")
        entities = parsed.get("entities", {})
        requires_confirmation = parsed.get("requires_confirmation", False)
        reply = parsed.get("reply", "")

        # Execute read-only actions directly
        if not requires_confirmation:
            if intent == "LIST_TASKS":
                search_query = entities.get("search", "")
                tasks = Task.objects.filter(user=request.user)
                if search_query:
                    tasks = tasks.filter(title__icontains=search_query)

                # Append list of matching tasks to the reply
                task_list_str = "\n".join([f"- {t.title} ({t.priority})" for t in tasks[:5]])
                if task_list_str:
                    reply += f"\n\nTopilgan vazifalar:\n{task_list_str}"
                else:
                    reply += "\n\nHech qanday mos keluvchi vazifa topilmadi."

            elif intent == "DAILY_PLAN":
                # Aggregate plan info
                today = datetime.date.today()
                tasks_today = Task.objects.filter(user=request.user, due_at__date=today).exclude(
                    status=TaskStatus.COMPLETED
                )
                habits_today = Habit.objects.filter(user=request.user)

                # Format plan
                task_lines = "\n".join([f"- {t.title}" for t in tasks_today])
                habit_lines = "\n".join([f"- {h.title}" for h in habits_today])

                reply += "\n\n📋 **Bugungi Reja:**\n"
                if task_lines:
                    reply += f"Vazifalar:\n{task_lines}\n"
                else:
                    reply += "Bugun bajarilishi lozim bo'lgan vazifalar yo'q. Ajoyib!\n"
                if habit_lines:
                    reply += f"\nOdatlar:\n{habit_lines}"

        # Save assistant message
        AIMessage.objects.create(conversation=conversation, sender=AIMessage.SenderType.ASSISTANT, text=reply)

        return Response(
            {
                "conversation_id": conversation.id,
                "reply": reply,
                "requires_confirmation": requires_confirmation,
                "pending_action": {"intent": intent, "entities": entities} if requires_confirmation else None,
            }
        )


class AIConfirmView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        conversation_id = request.data.get("conversation_id")
        intent = request.data.get("intent")
        entities = request.data.get("entities", {})

        if not intent:
            return Response({"error": "Intent kiritilmadi."}, status=status.HTTP_400_BAD_REQUEST)

        # Retrieve conversation
        if conversation_id:
            try:
                conversation = AIConversation.objects.get(id=conversation_id, user=request.user)
            except (AIConversation.DoesNotExist, ValueError):
                return Response({"error": "Conversation topilmadi."}, status=status.HTTP_404_NOT_FOUND)
        else:
            return Response({"error": "Conversation ID talab etiladi."}, status=status.HTTP_400_BAD_REQUEST)

        # Execute the database modification
        success_msg = "Muvaffaqiyatli bajarildi!"
        try:
            if intent == "CREATE_TASK":
                Task.objects.create(
                    user=request.user,
                    title=entities.get("title", "Yangi vazifa"),
                    priority=entities.get("priority", TaskPriority.MEDIUM),
                )
                success_msg = f"'{entities.get('title')}' vazifasi muvaffaqiyatli yaratildi!"

            elif intent == "CREATE_REMINDER":
                remind_at_str = entities.get("remind_at")
                remind_at = parse_datetime(remind_at_str) if remind_at_str else timezone.now()

                Reminder.objects.create(
                    user=request.user, title=entities.get("title", "Yangi eslatma"), remind_at=remind_at
                )
                success_msg = f"'{entities.get('title')}' eslatmasi muvaffaqiyatli yaratildi!"

            elif intent == "COMPLETE_TASK":
                task_id = entities.get("task_id")
                if task_id:
                    Task.objects.filter(user=request.user, id=task_id).update(status=TaskStatus.COMPLETED)
                    success_msg = "Vazifa bajarildi deb belgilandi!"
                else:
                    return Response({"error": "Vazifa ID topilmadi."}, status=status.HTTP_400_BAD_REQUEST)

            elif intent == "RESCHEDULE_TASK":
                task_id = entities.get("task_id")
                due_at_str = entities.get("due_at")
                if task_id and due_at_str:
                    due_at = parse_datetime(due_at_str)
                    Task.objects.filter(user=request.user, id=task_id).update(due_at=due_at)
                    success_msg = "Vazifa muddati muvaffaqiyatli o'zgartirildi!"
                else:
                    return Response({"error": "Parametrlar yetarli emas."}, status=status.HTTP_400_BAD_REQUEST)
            else:
                return Response({"error": f"Noma'lum intent: '{intent}'"}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Failed to confirm mutations: {e}")
            return Response(
                {"error": "Amalni bajarishda xatolik yuz berdi."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        # Log AI success response in messages history
        AIMessage.objects.create(conversation=conversation, sender=AIMessage.SenderType.ASSISTANT, text=success_msg)

        return Response({"reply": success_msg})
