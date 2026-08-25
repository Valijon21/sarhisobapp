import datetime
import json
import logging
import re

from django.utils import timezone
from django.utils.dateparse import parse_datetime, parse_date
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
    "You are Sarhisob AI, a smart assistant. Analyze user requests to plan, capture, and coordinate tasks/reminders/habits.\n"
    "Always output a JSON object with these keys:\n"
    "1. 'intent': one of ['CREATE_TASK', 'CREATE_REMINDER', 'COMPLETE_TASK', 'RESCHEDULE_TASK', 'LIST_TASKS', 'LIST_REMINDERS', 'LIST_HABITS', 'DAILY_PLAN', 'UNKNOWN']\n"
    "2. 'entities': extracted values (e.g. title, remind_at for CREATE_REMINDER; title, priority for CREATE_TASK; task_id for COMPLETE_TASK; task_id, due_at for RESCHEDULE_TASK; search for LIST_TASKS)\n"
    "3. 'requires_confirmation': boolean (true for database writes: CREATE_TASK, CREATE_REMINDER, COMPLETE_TASK, RESCHEDULE_TASK; false for LIST_TASKS, LIST_REMINDERS, LIST_HABITS, DAILY_PLAN, UNKNOWN or when parameters are missing)\n"
    "4. 'reply': string response explaining the action, or listing results, in Uzbek. Make sure to generate a warm, conversational natural paragraph response for list intents summarizing all info, which is directly suitable to read out loud to the user.\n"
    "\n"
    "CRITICAL TIME RULES:\n"
    "- The user's timezone is Asia/Tashkent (UTC+5). ALL datetime values MUST include this offset.\n"
    "- 'remind_at' and 'due_at' MUST be full ISO 8601 format: YYYY-MM-DDTHH:MM:SS+05:00\n"
    "- When user says a time like '4:00' or '4 da', interpret it as 04:00 (24-hour). '16:00' means 16:00.\n"
    "- Time-of-day keywords: 'ertalab/ertalabki' = 04:00-11:59, 'tushdan keyin/kunduzi' = 12:00-17:59, 'kechqurun/kechki' = 18:00-23:59, 'tunda/tungi' = 00:00-03:59.\n"
    "- If user says 'ertalab 4:00' or 'ertalabki 4:00 ga', remind_at MUST be set to 04:00, NOT 09:00 or any other time.\n"
    "- NEVER override the user's explicitly stated time with a default. Use the EXACT time the user specified.\n"
    "- If only a date is given without time, default to 09:00+05:00 for that date.\n"
)


def _parse_robust_datetime(dt_str):
    """Parse a datetime string robustly, handling ISO 8601, date-only, and HH:MM formats."""
    if not dt_str:
        return None

    dt_str = dt_str.strip()
    import zoneinfo
    tashkent_tz = zoneinfo.ZoneInfo("Asia/Tashkent")

    # 1. Try standard ISO 8601 parse (handles '2026-08-24T04:00:00+05:00')
    result = parse_datetime(dt_str)
    if result:
        if timezone.is_naive(result):
            result = timezone.make_aware(result, timezone=tashkent_tz)
        return result

    # 2. Try date-only parse (handles '2026-08-24')
    parsed_date = parse_date(dt_str)
    if parsed_date:
        return timezone.make_aware(
            datetime.datetime.combine(parsed_date, datetime.time(9, 0)),
            timezone=tashkent_tz
        )

    # 3. Try HH:MM or H:MM format (handles '04:00', '4:00', '16:30')
    time_match = re.match(r'^(\d{1,2}):(\d{2})$', dt_str)
    if time_match:
        hour = int(time_match.group(1))
        minute = int(time_match.group(2))
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            today = timezone.localtime(timezone.now()).date()
            return timezone.make_aware(
                datetime.datetime.combine(today, datetime.time(hour, minute)),
                timezone=tashkent_tz
            )

    return None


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

        # Gather real-time database context for today
        today_start = timezone.localtime(timezone.now()).replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start + datetime.timedelta(days=1)
        
        tasks_db = Task.objects.filter(user=request.user).exclude(status=TaskStatus.COMPLETED)
        reminders_db = Reminder.objects.filter(user=request.user, remind_at__range=(today_start, today_end))
        habits_db = Habit.objects.filter(user=request.user)
        
        # Safe format calendar events if calendar_events is installed/configured
        try:
            from calendar_events.models import CalendarEvent
            events_db = CalendarEvent.objects.filter(user=request.user, start_time__range=(today_start, today_end))
        except Exception:
            events_db = []

        db_context_str = (
            f"\n\n[USER DATABASE CONTEXT FOR TODAY]\n"
            f"Current Local DateTime: {timezone.localtime(timezone.now()).strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"Today (Date): {today_start.strftime('%Y-%m-%d')}\n"
            f"Active Tasks:\n" + "\n".join([f"- ID: {t.id}, Title: {t.title}, Priority: {t.priority}, Due: {timezone.localtime(t.due_at).strftime('%Y-%m-%d %H:%M:%S') if t.due_at else 'None'}" for t in tasks_db]) + "\n"
            f"Reminders for Today:\n" + "\n".join([f"- ID: {r.id}, Title: {r.title}, Time: {timezone.localtime(r.remind_at).strftime('%H:%M')}" for r in reminders_db]) + "\n"
            f"Calendar Events for Today:\n" + "\n".join([f"- ID: {e.id}, Title: {e.title}, Start: {timezone.localtime(e.start_time).strftime('%H:%M')}, End: {timezone.localtime(e.end_time).strftime('%H:%M')}" for e in events_db]) + "\n"
            f"Active Habits:\n" + "\n".join([f"- Title: {h.title}" for h in habits_db]) + "\n"
        )

        dynamic_system_prompt = SYSTEM_PROMPT + db_context_str

        # Generate response
        provider = get_ai_provider()
        try:
            raw_response = provider.generate(prompt, system_instruction=dynamic_system_prompt)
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

        # Execute read-only actions directly (fallback details appended if chatbot didn't include them)
        if not requires_confirmation:
            if intent == "LIST_TASKS":
                search_query = entities.get("search", "")
                tasks = Task.objects.filter(user=request.user).exclude(status=TaskStatus.COMPLETED)
                if search_query:
                    tasks = tasks.filter(title__icontains=search_query)

                # Only append if the LLM's response doesn't look like it already has lists
                if "- " not in reply:
                    task_list_str = "\n".join([f"- {t.title} ({t.priority})" for t in tasks[:5]])
                    if task_list_str:
                        reply += f"\n\nTopilgan vazifalar:\n{task_list_str}"
                    else:
                        reply += "\n\nHech qanday mos keluvchi vazifa topilmadi."

            elif intent == "DAILY_PLAN":
                # Only append formatting details if not already generated by the AI
                if "bugungi reja" not in reply.lower():
                    today = timezone.localtime(timezone.now()).date()
                    tasks_today = Task.objects.filter(user=request.user, due_at__date=today).exclude(
                        status=TaskStatus.COMPLETED
                    )
                    habits_today = Habit.objects.filter(user=request.user)

                    task_lines = "\n".join([f"- {t.title}" for t in tasks_today])
                    habit_lines = "\n".join([f"- {h.title}" for h in habits_today])

                    reply += "\n\n📋 **Bugungi Reja:**\n"
                    if task_lines:
                        reply += f"Vazifalar:\n{task_lines}\n"
                    else:
                        reply += "Bugun bajarilishi lozim bo'lgan vazifalar yo'q. Ajoyib!\n"
                    if habit_lines:
                        reply += f"\nOdatlar:\n{habit_lines}"

            elif intent == "LIST_REMINDERS":
                today_start = timezone.localtime(timezone.now()).replace(hour=0, minute=0, second=0, microsecond=0)
                today_end = today_start + datetime.timedelta(days=7)
                reminders = Reminder.objects.filter(user=request.user, remind_at__range=(today_start, today_end))
                
                if "- " not in reply:
                    reminder_lines = "\n".join([f"- {r.title} ({timezone.localtime(r.remind_at).strftime('%Y-%m-%d %H:%M')})" for r in reminders])
                    if reminder_lines:
                        reply += f"\n\n**Eslatmalaringiz:**\n{reminder_lines}"
                    else:
                        reply += "\n\nYaqin kunlarda hech qanday eslatma topilmadi."

            elif intent == "LIST_HABITS":
                habits = Habit.objects.filter(user=request.user)
                if "- " not in reply:
                    habit_lines = "\n".join([f"- {h.title}" for h in habits])
                    if habit_lines:
                        reply += f"\n\n**Muntazam Odatlar:**\n{habit_lines}"
                    else:
                        reply += "\n\nHech qanday odat topilmadi."

        # Save assistant message
        AIMessage.objects.create(conversation=conversation, sender=AIMessage.SenderType.ASSISTANT, text=reply)

        auto_speak = intent in ["DAILY_PLAN", "LIST_TASKS", "LIST_REMINDERS", "LIST_HABITS"]

        return Response(
            {
                "conversation_id": conversation.id,
                "reply": reply,
                "requires_confirmation": requires_confirmation,
                "pending_action": {"intent": intent, "entities": entities} if requires_confirmation else None,
                "auto_speak": auto_speak,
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
                title_val = entities.get("title") or "Yangi vazifa"
                priority_val = entities.get("priority")
                if priority_val:
                    priority_val = str(priority_val).strip().lower()
                    if priority_val not in TaskPriority.values:
                        priority_val = TaskPriority.MEDIUM
                else:
                    priority_val = TaskPriority.MEDIUM

                Task.objects.create(
                    user=request.user,
                    title=title_val,
                    priority=priority_val,
                )
                success_msg = f"'{title_val}' vazifasi muvaffaqiyatli yaratildi!"

            elif intent == "CREATE_REMINDER":
                title_val = entities.get("title") or "Yangi eslatma"
                remind_at_str = entities.get("remind_at")
                remind_at = _parse_robust_datetime(remind_at_str)

                if not remind_at:
                    remind_at = timezone.now() + datetime.timedelta(hours=2)

                Reminder.objects.create(
                    user=request.user, title=title_val, remind_at=remind_at
                )
                success_msg = f"'{title_val}' eslatmasi muvaffaqiyatli yaratildi!"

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
                    due_at = _parse_robust_datetime(due_at_str)

                    if not due_at:
                        due_at = timezone.now() + datetime.timedelta(days=1)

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


class AINaturalLanguageParseView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        prompt_text = request.data.get("prompt", "").strip()
        if not prompt_text:
            return Response({"error": "Prompt kiritilmadi."}, status=status.HTTP_400_BAD_REQUEST)

        provider = get_ai_provider()
        sys_prompt = (
            "Analyze the user input in Uzbek/English and extract all tasks, reminders, or calendar events.\n"
            "Respond ONLY with a JSON object: {'items': [{'type': 'REMINDER'|'TASK'|'EVENT', 'title': '...', 'remind_at': 'ISO_DATETIME', 'priority': 'LOW'|'MEDIUM'|'HIGH'}]}"
        )
        try:
            raw_res = provider.generate(prompt_text, system_instruction=sys_prompt)
            parsed = json.loads(raw_res)
            items = parsed.get("items", []) if isinstance(parsed, dict) else (parsed if isinstance(parsed, list) else [])
        except Exception as e:
            logger.warning(f"AI Parse fallback triggered: {e}")
            items = []

        if not items:
            now = timezone.now()
            default_time = (now + datetime.timedelta(days=1)).replace(hour=10, minute=0, second=0, microsecond=0)
            items = [{"type": "REMINDER", "title": prompt_text, "remind_at": default_time.isoformat()}]

        created_summary = []
        for item in items:
            item_type = item.get("type", "REMINDER").upper()
            title = item.get("title", prompt_text)
            dt_str = item.get("remind_at") or item.get("due_at")
            dt_val = parse_datetime(dt_str) if dt_str else timezone.now() + datetime.timedelta(hours=2)

            if item_type == "TASK":
                t = Task.objects.create(
                    user=request.user,
                    title=title,
                    priority=item.get("priority", TaskPriority.MEDIUM),
                    due_at=dt_val,
                )
                created_summary.append({"id": str(t.id), "type": "TASK", "title": t.title, "time": dt_val.isoformat()})
            elif item_type == "EVENT":
                from calendar_events.models import CalendarEvent

                e = CalendarEvent.objects.create(
                    user=request.user,
                    title=title,
                    start_time=dt_val,
                    end_time=dt_val + datetime.timedelta(hours=1),
                )
                created_summary.append({"id": str(e.id), "type": "EVENT", "title": e.title, "time": dt_val.isoformat()})
            else:
                r = Reminder.objects.create(user=request.user, title=title, remind_at=dt_val)
                created_summary.append({"id": str(r.id), "type": "REMINDER", "title": r.title, "time": dt_val.isoformat()})

        reply_text = f"Muvaffaqiyatli {len(created_summary)} ta element yaratildi!"
        return Response({"reply": reply_text, "created_items": created_summary}, status=status.HTTP_201_CREATED)


class AIConversationListView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        conversations = AIConversation.objects.filter(user=request.user).order_by("-created_at")
        data = []
        for conv in conversations:
            first_msg = (
                conv.messages.filter(sender=AIMessage.SenderType.USER)
                .order_by("created_at")
                .first()
            )
            title = first_msg.text[:50] + "..." if first_msg else "Yangi suhbat"
            data.append(
                {
                    "id": str(conv.id),
                    "title": title,
                    "created_at": conv.created_at.isoformat(),
                }
            )
        return Response(data)

    def post(self, request):
        conversation = AIConversation.objects.create(user=request.user)
        return Response(
            {
                "id": str(conversation.id),
                "title": "Yangi suhbat",
                "created_at": conversation.created_at.isoformat(),
            },
            status=status.HTTP_201_CREATED,
        )


class AIConversationDetailView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request, conversation_id):
        try:
            conversation = AIConversation.objects.get(id=conversation_id, user=request.user)
        except (AIConversation.DoesNotExist, ValueError):
            return Response({"error": "Suhbat topilmadi."}, status=status.HTTP_404_NOT_FOUND)

        messages = conversation.messages.all().order_by("created_at")
        data = [
            {
                "id": str(msg.id),
                "sender": msg.sender,
                "text": msg.text,
                "created_at": msg.created_at.isoformat(),
            }
            for msg in messages
        ]
        return Response(data)

    def delete(self, request, conversation_id):
        try:
            conversation = AIConversation.objects.get(id=conversation_id, user=request.user)
        except (AIConversation.DoesNotExist, ValueError):
            return Response({"error": "Suhbat topilmadi."}, status=status.HTTP_404_NOT_FOUND)

        conversation.delete()
        return Response({"status": "deleted"}, status=status.HTTP_200_OK)

