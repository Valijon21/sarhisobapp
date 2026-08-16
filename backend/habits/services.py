import datetime

from django.db import transaction

from habits.models import HabitCompletion


def recalculate_habit_streak(habit):
    completions = habit.completions.all().order_by("-completed_date")
    if not completions.exists():
        habit.streak_count = 0
        habit.save()
        return 0

    if habit.recurrence_type == "daily":
        today = datetime.date.today()
        latest_date = completions[0].completed_date
        if latest_date < today - datetime.timedelta(days=1):
            habit.streak_count = 0
            habit.save()
            return 0

        streak = 0
        current_date = latest_date
        completion_dates = set(c.completed_date for c in completions)
        while current_date in completion_dates:
            streak += 1
            current_date -= datetime.timedelta(days=1)

        habit.streak_count = streak
        habit.save()
        return streak

    else:  # weekly
        today = datetime.date.today()
        completion_weeks = set(c.completed_date.isocalendar()[:2] for c in completions)

        latest_year, latest_week = completions[0].completed_date.isocalendar()[:2]
        today_year, today_week, _ = today.isocalendar()

        def get_start_of_week(year, week):
            # parse Monday of the ISO week
            return datetime.datetime.strptime(f"{year}-W{week}-1", "%G-W%V-%u").date()

        latest_week_start = get_start_of_week(latest_year, latest_week)
        current_week_start = get_start_of_week(today_year, today_week)

        if latest_week_start < current_week_start - datetime.timedelta(weeks=1):
            habit.streak_count = 0
            habit.save()
            return 0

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
