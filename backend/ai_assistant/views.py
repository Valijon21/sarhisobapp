import datetime
import json
import logging
import re

from django.db import transaction
from django.db.models import F, OuterRef, Subquery
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_datetime, parse_date
from rest_framework import permissions, serializers, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from ai_assistant.models import AIActionProposal, AIConversation, AIMessage
from ai_assistant.providers import get_ai_provider
from calendar_events.serializers import CalendarEventSerializer
from common.local_time import user_timezone
from common.pagination import OptionalPageNumberPagination
from habits.models import Habit
from reminders.models import Reminder
from reminders.serializers import ReminderSerializer
from tasks.models import Task, TaskPriority, TaskStatus
from tasks.serializers import TaskSerializer
from tasks.views import cascade_task_status

logger = logging.getLogger("ai_assistant")
WRITE_INTENTS = {"CREATE_TASK", "CREATE_REMINDER", "COMPLETE_TASK", "RESCHEDULE_TASK"}


def save_ai_item(serializer_class, request, data):
    serializer = serializer_class(data=data, context={"request": request})
    serializer.is_valid(raise_exception=True)
    return serializer.save(user=request.user)

SYSTEM_PROMPT = (
    "You are Sarhisob AI, a smart assistant. Analyze user requests to plan, capture, and coordinate tasks/reminders/habits.\n"
    "Always output a JSON object with these keys:\n"
    "1. 'intent': one of ['CREATE_TASK', 'CREATE_REMINDER', 'COMPLETE_TASK', 'RESCHEDULE_TASK', 'LIST_TASKS', 'LIST_REMINDERS', 'LIST_HABITS', 'DAILY_PLAN', 'UNKNOWN']\n"
    "2. 'entities': extracted values (e.g. title, remind_at for CREATE_REMINDER; title, priority for CREATE_TASK; task_id for COMPLETE_TASK; task_id, due_at for RESCHEDULE_TASK; search for LIST_TASKS)\n"
    "3. 'requires_confirmation': boolean (true for database writes: CREATE_TASK, CREATE_REMINDER, COMPLETE_TASK, RESCHEDULE_TASK; false for LIST_TASKS, LIST_REMINDERS, LIST_HABITS, DAILY_PLAN, UNKNOWN or when parameters are missing)\n"
    "4. 'reply': string response explaining the action, or listing results, in Uzbek. Make sure to generate a warm, conversational natural paragraph response for list intents summarizing all info, which is directly suitable to read out loud to the user.\n"
    "\n"
    "CRITICAL TIME RULES:\n"
    "- The user's timezone is {tz_name} (UTC{utc_offset}). ALL datetime values MUST include this offset.\n"
    "- 'remind_at' and 'due_at' MUST be full ISO 8601 format: YYYY-MM-DDTHH:MM:SS{utc_offset}\n"
    "- When user says a time like '4:00' or '4 da', interpret it as 04:00 (24-hour). '16:00' means 16:00.\n"
    "- Time-of-day keywords: 'ertalab/ertalabki' = 04:00-11:59, 'tushdan keyin/kunduzi' = 12:00-17:59, 'kechqurun/kechki' = 18:00-23:59, 'tunda/tungi' = 00:00-03:59.\n"
    "- If user says 'ertalab 4:00' or 'ertalabki 4:00 ga', remind_at MUST be set to 04:00, NOT 09:00 or any other time.\n"
    "- NEVER override the user's explicitly stated time with a default. Use the EXACT time the user specified.\n"
    "- If only a date is given without time, default to 09:00{utc_offset} for that date.\n"
)


def _parse_robust_datetime(dt_str, tz):
    """Parse a datetime string robustly (ISO 8601, date-only, HH:MM), reading naive values in the user's timezone."""
    if not isinstance(dt_str, str) or not dt_str:
        return None

    dt_str = dt_str.strip()

    # 1. Try standard ISO 8601 parse (handles '2026-08-24T04:00:00+05:00')
    result = parse_datetime(dt_str)
    if result:
        if timezone.is_naive(result):
            result = timezone.make_aware(result, timezone=tz)
        return result

    # 2. Try date-only parse (handles '2026-08-24')
    parsed_date = parse_date(dt_str)
    if parsed_date:
        return timezone.make_aware(
            datetime.datetime.combine(parsed_date, datetime.time(9, 0)),
            timezone=tz
        )

    # 3. Try HH:MM or H:MM format (handles '04:00', '4:00', '16:30')
    time_match = re.match(r'^(\d{1,2}):(\d{2})$', dt_str)
    if time_match:
        hour = int(time_match.group(1))
        minute = int(time_match.group(2))
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            today = timezone.localdate(timezone=tz)
            return timezone.make_aware(
                datetime.datetime.combine(today, datetime.time(hour, minute)),
                timezone=tz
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

        # The 10 latest earlier messages, oldest first; the new message is added to the prompt separately.
        history_msgs = reversed(conversation.messages.order_by("-created_at", "-pk")[:10])
        AIMessage.objects.create(conversation=conversation, sender=AIMessage.SenderType.USER, text=message_text)
        history_context = ""
        for msg in history_msgs:
            history_context += f"{msg.sender.upper()}: {msg.text}\n"

        prompt = f"History:\n{history_context}\nUser: {message_text}\nJSON Output:"

        # Gather real-time database context for today in the user's timezone
        tz = user_timezone(request.user)
        now_local = timezone.localtime(timezone.now(), tz)
        today_start = now_local.replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start + datetime.timedelta(days=1)

        def local(dt, fmt):
            return timezone.localtime(dt, tz).strftime(fmt)

        # Capped so a user with thousands of tasks does not blow up the prompt.
        tasks_db = (
            Task.objects.filter(user=request.user)
            .exclude(status=TaskStatus.COMPLETED)
            .order_by(F("due_at").asc(nulls_last=True), "-created_at")[:50]
        )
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
            f"Current Local DateTime: {now_local.strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"Today (Date): {today_start.strftime('%Y-%m-%d')}\n"
            f"Active Tasks:\n" + "\n".join([f"- ID: {t.id}, Title: {t.title}, Priority: {t.priority}, Due: {local(t.due_at, '%Y-%m-%d %H:%M:%S') if t.due_at else 'None'}" for t in tasks_db]) + "\n"
            f"Reminders for Today:\n" + "\n".join([f"- ID: {r.id}, Title: {r.title}, Time: {local(r.remind_at, '%H:%M')}" for r in reminders_db]) + "\n"
            f"Calendar Events for Today:\n" + "\n".join([f"- ID: {e.id}, Title: {e.title}, Start: {local(e.start_time, '%H:%M')}, End: {local(e.end_time, '%H:%M')}" for e in events_db]) + "\n"
            f"Active Habits:\n" + "\n".join([f"- Title: {h.title}" for h in habits_db]) + "\n"
        )

        offset = now_local.strftime("%z")
        system_prompt = SYSTEM_PROMPT.format(tz_name=str(tz), utc_offset=f"{offset[:3]}:{offset[3:]}")
        dynamic_system_prompt = system_prompt + db_context_str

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
        requires_confirmation = (
            parsed.get("requires_confirmation") is True
            and isinstance(intent, str) and intent in WRITE_INTENTS and isinstance(entities, dict)
        )
        if not isinstance(entities, dict):
            entities = {}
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
                    tasks_today = Task.objects.filter(
                        user=request.user, due_at__gte=today_start, due_at__lt=today_end
                    ).exclude(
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
                week_end = today_start + datetime.timedelta(days=7)
                reminders = Reminder.objects.filter(user=request.user, remind_at__range=(today_start, week_end))
                
                if "- " not in reply:
                    reminder_lines = "\n".join([f"- {r.title} ({local(r.remind_at, '%Y-%m-%d %H:%M')})" for r in reminders])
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
        pending_action = None
        if requires_confirmation:
            proposal = AIActionProposal.objects.create(conversation=conversation, intent=intent, entities=entities)
            pending_action = {"id": proposal.pk, "intent": intent, "entities": entities}

        return Response(
            {
                "conversation_id": conversation.id,
                "reply": reply,
                "requires_confirmation": requires_confirmation,
                "pending_action": pending_action,
                "auto_speak": auto_speak,
            }
        )


class AIConfirmView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @transaction.atomic
    def post(self, request):
        conversation_id = serializers.UUIDField().run_validation(request.data.get("conversation_id"))
        conversation = get_object_or_404(AIConversation, id=conversation_id, user=request.user)
        proposal_id = serializers.UUIDField().run_validation(request.data.get("proposal_id"))
        proposal = get_object_or_404(AIActionProposal.objects.select_for_update(), pk=proposal_id, conversation=conversation)
        if proposal.result is not None:
            return Response({"reply": proposal.result})
        if proposal.created_at < timezone.now() - datetime.timedelta(minutes=15):
            return Response({"error": "Taklifning amal qilish muddati tugagan."}, status=status.HTTP_410_GONE)
        intent, entities = proposal.intent, proposal.entities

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

                save_ai_item(
                    TaskSerializer, request, {"title": title_val, "priority": priority_val}
                )
                success_msg = f"'{title_val}' vazifasi muvaffaqiyatli yaratildi!"

            elif intent == "CREATE_REMINDER":
                title_val = entities.get("title") or "Yangi eslatma"
                remind_at_str = entities.get("remind_at")
                remind_at = _parse_robust_datetime(remind_at_str, user_timezone(request.user))

                if not remind_at:
                    remind_at = timezone.now() + datetime.timedelta(hours=2)

                save_ai_item(
                    ReminderSerializer, request, {"title": title_val, "remind_at": remind_at}
                )
                success_msg = f"'{title_val}' eslatmasi muvaffaqiyatli yaratildi!"

            elif intent == "COMPLETE_TASK":
                task_id = entities.get("task_id")
                if task_id:
                    task = get_object_or_404(Task, user=request.user, id=serializers.UUIDField().run_validation(task_id))
                    task.status = TaskStatus.COMPLETED
                    task.save()
                    cascade_task_status(task, TaskStatus.COMPLETED)
                    success_msg = "Vazifa bajarildi deb belgilandi!"
                else:
                    return Response({"error": "Vazifa ID topilmadi."}, status=status.HTTP_400_BAD_REQUEST)

            elif intent == "RESCHEDULE_TASK":
                task_id = entities.get("task_id")
                due_at_str = entities.get("due_at")
                if task_id and due_at_str:
                    due_at = _parse_robust_datetime(due_at_str, user_timezone(request.user))

                    if not due_at:
                        due_at = timezone.now() + datetime.timedelta(days=1)

                    task = get_object_or_404(Task, user=request.user, id=serializers.UUIDField().run_validation(task_id))
                    task.due_at = due_at
                    task.save()
                    success_msg = "Vazifa muddati muvaffaqiyatli o'zgartirildi!"
                else:
                    return Response({"error": "Parametrlar yetarli emas."}, status=status.HTTP_400_BAD_REQUEST)
            else:
                return Response({"error": f"Noma'lum intent: '{intent}'"}, status=status.HTTP_400_BAD_REQUEST)
        except (ValueError, TypeError) as exc:
            raise ValidationError("Amal parametrlari noto'g'ri.") from exc

        # Log AI success response in messages history
        AIMessage.objects.create(conversation=conversation, sender=AIMessage.SenderType.ASSISTANT, text=success_msg)
        proposal.result = success_msg
        proposal.save(update_fields=["result"])

        return Response({"reply": success_msg})


class AINaturalLanguageParseView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @transaction.atomic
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
            dt_val = _parse_robust_datetime(dt_str, user_timezone(request.user)) if dt_str else timezone.now() + datetime.timedelta(hours=2)
            if not dt_val:
                raise ValidationError("AI qaytargan sana noto'g'ri.")

            if item_type == "TASK":
                t = save_ai_item(
                    TaskSerializer, request,
                    {"title": title, "priority": str(item.get("priority", TaskPriority.MEDIUM)).lower(), "due_at": dt_val},
                )
                created_summary.append({"id": str(t.id), "type": "TASK", "title": t.title, "time": dt_val.isoformat()})
            elif item_type == "EVENT":
                e = save_ai_item(
                    CalendarEventSerializer, request,
                    {"title": title, "start_time": dt_val, "end_time": dt_val + datetime.timedelta(hours=1)},
                )
                created_summary.append({"id": str(e.id), "type": "EVENT", "title": e.title, "time": dt_val.isoformat()})
            else:
                r = save_ai_item(ReminderSerializer, request, {"title": title, "remind_at": dt_val})
                created_summary.append({"id": str(r.id), "type": "REMINDER", "title": r.title, "time": dt_val.isoformat()})

        reply_text = f"Muvaffaqiyatli {len(created_summary)} ta element yaratildi!"
        return Response({"reply": reply_text, "created_items": created_summary}, status=status.HTTP_201_CREATED)


class AIConversationListView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        first_message = AIMessage.objects.filter(conversation_id=OuterRef("pk"), sender=AIMessage.SenderType.USER)
        conversations = AIConversation.objects.filter(user=request.user).annotate(
            first_text=Subquery(first_message.order_by("created_at", "pk").values("text")[:1])
        ).order_by("-created_at")
        paginator = OptionalPageNumberPagination()
        page = paginator.paginate_queryset(conversations, request)
        data = []
        for conv in page if page is not None else conversations:
            title = conv.first_text[:50] + "..." if conv.first_text is not None else "Yangi suhbat"
            data.append(
                {
                    "id": str(conv.id),
                    "title": title,
                    "created_at": conv.created_at.isoformat(),
                }
            )
        return paginator.get_paginated_response(data) if page is not None else Response(data)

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
        paginator = OptionalPageNumberPagination()
        page = paginator.paginate_queryset(messages, request)
        data = [
            {
                "id": str(msg.id),
                "sender": msg.sender,
                "text": msg.text,
                "created_at": msg.created_at.isoformat(),
            }
            for msg in (page if page is not None else messages)
        ]
        return paginator.get_paginated_response(data) if page is not None else Response(data)

    def delete(self, request, conversation_id):
        try:
            conversation = AIConversation.objects.get(id=conversation_id, user=request.user)
        except (AIConversation.DoesNotExist, ValueError):
            return Response({"error": "Suhbat topilmadi."}, status=status.HTTP_404_NOT_FOUND)

        conversation.delete()
        return Response({"status": "deleted"}, status=status.HTTP_200_OK)

