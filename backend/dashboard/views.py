import datetime

from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from common.local_time import user_timezone
from habits.models import Habit
from habits.serializers import HabitSerializer
from reminders.models import Reminder, ReminderStatus
from reminders.serializers import ReminderSerializer
from tasks.models import Task, TaskPriority, TaskStatus
from tasks.serializers import TaskSerializer


class TodayDashboardView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        user = request.user
        now = timezone.now()
        tz = user_timezone(user)
        today = timezone.localdate(now, tz)
        day_start = datetime.datetime.combine(today, datetime.time.min, tzinfo=tz)
        day_end = datetime.datetime.combine(today + datetime.timedelta(days=1), datetime.time.min, tzinfo=tz)

        # 1. Today's Tasks (due today, not completed / skipped)
        tasks_today = Task.objects.filter(user=user, due_at__gte=day_start, due_at__lt=day_end).exclude(
            status__in=[TaskStatus.COMPLETED, TaskStatus.SKIPPED]
        )

        # 2. Overdue Tasks (due past now, not completed / skipped, not today's tasks)
        overdue_tasks = (
            Task.objects.filter(user=user, due_at__lt=now)
            .exclude(status__in=[TaskStatus.COMPLETED, TaskStatus.SKIPPED])
            .exclude(due_at__gte=day_start, due_at__lt=day_end)
        )

        # 3. Priority Tasks (High/Urgent priority, pending/in_progress)
        priority_tasks = Task.objects.filter(user=user, priority__in=[TaskPriority.HIGH, TaskPriority.URGENT]).exclude(
            status__in=[TaskStatus.COMPLETED, TaskStatus.SKIPPED]
        )

        # 4. Habits for today
        habits_today = Habit.objects.filter(user=user).prefetch_related("completions")

        # 5. Next Pending Reminder (closest in the future)
        next_reminder = (
            Reminder.objects.filter(user=user, status=ReminderStatus.PENDING, remind_at__gte=now)
            .order_by("remind_at")
            .first()
        )

        # 6. All Pending Reminders (sorted by remind_at)
        reminders_today = Reminder.objects.filter(user=user, status=ReminderStatus.PENDING).order_by("remind_at")

        # Serialized data
        tasks_today_serial = TaskSerializer(tasks_today, many=True).data
        overdue_tasks_serial = TaskSerializer(overdue_tasks, many=True).data
        priority_tasks_serial = TaskSerializer(priority_tasks, many=True).data
        habits_today_serial = HabitSerializer(habits_today, many=True).data
        next_reminder_serial = ReminderSerializer(next_reminder).data if next_reminder else None
        reminders_today_serial = ReminderSerializer(reminders_today, many=True, context={"request": request}).data

        # Build response payload
        return Response(
            {
                "tasks_today": tasks_today_serial,
                "overdue_tasks": overdue_tasks_serial,
                "priority_tasks": priority_tasks_serial,
                "habits_today": habits_today_serial,
                "next_reminder": next_reminder_serial,
                "reminders_today": reminders_today_serial,
                "server_time": now.isoformat(),
            }
        )


class UpcomingDashboardView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        user = request.user
        now = timezone.now()
        seven_days_later = now + datetime.timedelta(days=7)

        # Tasks due in the next 7 days
        upcoming_tasks = (
            Task.objects.filter(user=user, due_at__range=(now, seven_days_later))
            .exclude(status__in=[TaskStatus.COMPLETED, TaskStatus.SKIPPED])
            .order_by("due_at")
        )

        # Reminders in the next 7 days
        upcoming_reminders = Reminder.objects.filter(
            user=user, status=ReminderStatus.PENDING, remind_at__range=(now, seven_days_later)
        ).order_by("remind_at")

        return Response(
            {
                "tasks": TaskSerializer(upcoming_tasks, many=True).data,
                "reminders": ReminderSerializer(upcoming_reminders, many=True).data,
                "server_time": now.isoformat(),
            }
        )
