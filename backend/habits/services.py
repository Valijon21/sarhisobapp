import datetime

from django.db import transaction

from common.local_time import user_localdate
from habits.models import HabitCompletion


def streak_cutoff(habit, today):
    """The oldest last completion that keeps a streak alive: yesterday, or any day of last week for weekly habits."""
    if habit.recurrence_type == "daily":
        return today - datetime.timedelta(days=1)
    return today - datetime.timedelta(days=today.weekday() + 7)


def current_streak(habit, last_completed, today):
    """The saved streak is only recalculated on writes, so hide it once the habit has been skipped."""
    return habit.streak_count if last_completed and last_completed >= streak_cutoff(habit, today) else 0


def recalculate_habit_streak(habit):
    completions = habit.completions.all().order_by("-completed_date")
    if not completions.exists() or completions[0].completed_date < streak_cutoff(habit, user_localdate(habit.user)):
        habit.streak_count = 0
        habit.save()
        return 0

    if habit.recurrence_type == "daily":
        latest_date = completions[0].completed_date
        streak = 0
        current_date = latest_date
        completion_dates = {c.completed_date for c in completions}
        while current_date in completion_dates:
            streak += 1
            current_date -= datetime.timedelta(days=1)

        habit.streak_count = streak
        habit.save()
        return streak

    # weekly
    completion_weeks = {c.completed_date.isocalendar()[:2] for c in completions}

    latest_year, latest_week = completions[0].completed_date.isocalendar()[:2]

    def get_start_of_week(year, week):
        # parse Monday of the ISO week
        return datetime.datetime.strptime(f"{year}-W{week}-1", "%G-W%V-%u").date()

    latest_week_start = get_start_of_week(latest_year, latest_week)

    streak = 0
    check_week_start = latest_week_start
    while True:
        check_year, check_week, _ = check_week_start.isocalendar()
        if (check_year, check_week) in completion_weeks:
            streak += 1
            check_week_start -= datetime.timedelta(weeks=1)
        else:
            break

    habit.streak_count = streak
    habit.save()
    return streak


def record_habit_completion(habit, completed_date):
    with transaction.atomic():
        completion, created = HabitCompletion.objects.get_or_create(habit=habit, completed_date=completed_date)
        recalculate_habit_streak(habit)
        return completion, created


def remove_habit_completion(habit, completed_date):
    with transaction.atomic():
        HabitCompletion.objects.filter(habit=habit, completed_date=completed_date).delete()
        recalculate_habit_streak(habit)
