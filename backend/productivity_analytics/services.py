from datetime import timedelta

from django.utils import timezone

from habits.models import Habit, HabitCompletion
from reminders.models import Reminder, ReminderStatus
from tasks.models import Task, TaskStatus


def get_productivity_stats(user, range_type="week"):
    now = timezone.now()
    if range_type == "month":
        days_limit = 30
    else:
        days_limit = 7

    start_date = (now - timedelta(days=days_limit - 1)).date()
    end_date = now.date()

    # 1. Task Statistics
    tasks_qs = Task.objects.filter(user=user)
    total_tasks = tasks_qs.count()
    completed_tasks = tasks_qs.filter(status=TaskStatus.COMPLETED).count()
    in_progress_tasks = tasks_qs.filter(status=TaskStatus.IN_PROGRESS).count()
    pending_tasks = tasks_qs.filter(status=TaskStatus.PENDING).count()

    # Overdue tasks: due date has passed, and tasks are not completed/skipped/in_progress
    overdue_tasks = tasks_qs.filter(due_at__lt=now, status__in=[TaskStatus.PENDING, TaskStatus.IN_PROGRESS]).count()

    completion_rate = round((completed_tasks / total_tasks * 100), 1) if total_tasks > 0 else 0.0

    # 2. Reminder Statistics
    reminders_qs = Reminder.objects.filter(user=user)

    sent_reminders = reminders_qs.filter(status=ReminderStatus.SENT).count()
    snoozed_reminders = reminders_qs.filter(status=ReminderStatus.SNOOZED).count()
    missed_reminders = reminders_qs.filter(status=ReminderStatus.MISSED).count()
    pending_reminders = reminders_qs.filter(status=ReminderStatus.PENDING).count()

    # Triggered: reminders that are not pending
    triggered_count = sent_reminders + snoozed_reminders + missed_reminders
    miss_rate = round((missed_reminders / triggered_count * 100), 1) if triggered_count > 0 else 0.0

    # 3. Habit Statistics
    habits_qs = Habit.objects.filter(user=user)
    active_habits = habits_qs.count()

    # Streaks summary
    streaks_list = []
    for habit in habits_qs:
        streaks_list.append(
            {
                "id": str(habit.id),
                "title": habit.title,
                "streak_count": habit.streak_count,
                "recurrence_type": habit.recurrence_type,
            }
        )

    # Compliance calculations. For each active habit, we check the completions count in the range.
    completions_in_range = HabitCompletion.objects.filter(
        habit__user=user, completed_date__range=(start_date, end_date)
    ).count()

    # Maximum possible completions in range = active_habits * days_limit
    possible_completions = active_habits * days_limit
    habit_compliance_rate = (
        round((completions_in_range / possible_completions * 100), 1) if possible_completions > 0 else 0.0
    )

    # 4. Time series report data (daily logs)
    daily_history = []
    current_date = start_date
    while current_date <= end_date:
        tasks_count = Task.objects.filter(user=user, status=TaskStatus.COMPLETED, updated_at__date=current_date).count()

        habits_count = HabitCompletion.objects.filter(habit__user=user, completed_date=current_date).count()

        daily_history.append(
            {
                "date": current_date.isoformat(),
                "display_date": current_date.strftime("%d-%b"),
                "completed_tasks": tasks_count,
                "completed_habits": habits_count,
            }
        )
        current_date += timedelta(days=1)

    return {
        "range_type": range_type,
        "tasks": {
            "total": total_tasks,
            "completed": completed_tasks,
            "in_progress": in_progress_tasks,
            "pending": pending_tasks,
            "overdue": overdue_tasks,
            "completion_rate": completion_rate,
        },
        "reminders": {
            "sent": sent_reminders,
            "snoozed": snoozed_reminders,
            "missed": missed_reminders,
            "pending": pending_reminders,
            "triggered_total": triggered_count,
            "miss_rate": miss_rate,
        },
        "habits": {
            "active_count": active_habits,
            "completions_in_range": completions_in_range,
            "compliance_rate": habit_compliance_rate,
            "streaks": streaks_list,
        },
        "daily_history": daily_history,
    }
