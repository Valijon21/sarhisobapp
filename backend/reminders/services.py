import calendar
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from django.db import transaction
from django.utils import timezone

from reminders.models import RecurrenceRule, RecurrenceType, Reminder, ReminderStatus


def calculate_next_occurrence(recurrence_rule: RecurrenceRule, current_time: datetime) -> datetime | None:
    """
    Calculates the next occurrence for a given recurrence rule after current_time.
    Calculations are done in the user's localized timezone keeping local wall time consistent.
    """
    if recurrence_rule.recurrence_type == RecurrenceType.ONE_TIME:
        return None

    # Get local timezone
    tz_name = "UTC"
    if recurrence_rule.user and hasattr(recurrence_rule.user, "profile"):
        tz_name = recurrence_rule.user.profile.timezone or "UTC"
    tz = ZoneInfo(tz_name)

    # Localize input times
    local_current = current_time.astimezone(tz)

    # Base start time from the first reminder occurrence
    first_reminder = recurrence_rule.reminders.order_by("remind_at").first()
    start_time = first_reminder.remind_at if first_reminder else current_time
    local_start = start_time.astimezone(tz)

    # Apply end count constraints
    if recurrence_rule.end_count:
        count = recurrence_rule.reminders.count()
        if count >= recurrence_rule.end_count:
            return None

    next_local = None

    if recurrence_rule.recurrence_type == RecurrenceType.DAILY:
        next_local = local_current + timedelta(days=recurrence_rule.interval)
        next_local = next_local.replace(
            hour=local_start.hour, minute=local_start.minute, second=local_start.second, microsecond=0
        )
        while next_local <= local_current:
            next_local += timedelta(days=recurrence_rule.interval)

    elif recurrence_rule.recurrence_type == RecurrenceType.WEEKLY:
        # Default to local start weekday if days_of_week not specified
        if recurrence_rule.days_of_week:
            days = {int(d) for d in recurrence_rule.days_of_week.split(",") if d.strip().isdigit()}
        else:
            days = {local_start.weekday()}

        max_days = 365 * 10
        found_date = None
        for offset in range(1, max_days):
            d = local_current.date() + timedelta(days=offset)
            # Find start Monday and target Monday to check interval weeks offset
            d_monday = d - timedelta(days=d.weekday())
            start_monday = local_start.date() - timedelta(days=local_start.weekday())
            weeks_diff = (d_monday - start_monday).days // 7
            if weeks_diff >= 0 and weeks_diff % recurrence_rule.interval == 0:
                if d.weekday() in days:
                    found_date = d
                    break

        if found_date:
            next_local = datetime.combine(found_date, local_start.time(), tzinfo=tz)
        else:
            return None

    elif recurrence_rule.recurrence_type == RecurrenceType.MONTHLY:
        start_year = local_start.year
        start_month = local_start.month
        current_months_since_start = (local_current.year - start_year) * 12 + (local_current.month - start_month)
        elapsed_intervals = max(0, current_months_since_start) // recurrence_rule.interval

        for idx in range(elapsed_intervals, elapsed_intervals + 120):  # limit search to 10 years
            candidate_months = (idx + 1) * recurrence_rule.interval
            m = start_month - 1 + candidate_months
            y = start_year + m // 12
            m = m % 12 + 1

            target_day = recurrence_rule.day_of_month or local_start.day
            last_day = calendar.monthrange(y, m)[1]
            day = min(target_day, last_day)

            candidate_date = datetime.combine(date(y, m, day), local_start.time(), tzinfo=tz)
            if candidate_date > local_current:
                next_local = candidate_date
                break

    elif recurrence_rule.recurrence_type == RecurrenceType.CUSTOM:
        # For custom recurrence, defaults to weekly if days_of_week is set, daily otherwise
        if recurrence_rule.days_of_week:
            days = {int(d) for d in recurrence_rule.days_of_week.split(",") if d.strip().isdigit()}
            max_days = 365 * 10
            found_date = None
            for offset in range(1, max_days):
                d = local_current.date() + timedelta(days=offset)
                d_monday = d - timedelta(days=d.weekday())
                start_monday = local_start.date() - timedelta(days=local_start.weekday())
                weeks_diff = (d_monday - start_monday).days // 7
                if weeks_diff >= 0 and weeks_diff % recurrence_rule.interval == 0:
                    if d.weekday() in days:
                        found_date = d
                        break
            if found_date:
                next_local = datetime.combine(found_date, local_start.time(), tzinfo=tz)
        else:
            next_local = local_current + timedelta(days=recurrence_rule.interval)
            next_local = next_local.replace(
                hour=local_start.hour, minute=local_start.minute, second=local_start.second, microsecond=0
            )
            while next_local <= local_current:
                next_local += timedelta(days=recurrence_rule.interval)

    if next_local:
        # Check end datetime constraint
        if recurrence_rule.end_datetime and next_local > recurrence_rule.end_datetime:
            return None
        return next_local

    return None


@transaction.atomic
def trigger_reminder_occurrence(reminder: Reminder) -> Reminder | None:
    """
    Marks the current reminder occurrence as SENT and returns the newly scheduled occurrence
    if the reminder is recurring.
    """
    reminder.status = ReminderStatus.SENT
    reminder.save()

    return schedule_next_occurrence(reminder)


def schedule_next_occurrence(reminder: Reminder) -> Reminder | None:
    if not reminder.recurrence_rule:
        return None

    next_remind_at = calculate_next_occurrence(reminder.recurrence_rule, reminder.remind_at)
    if not next_remind_at:
        return None

    return Reminder.objects.create(
        user_id=reminder.user_id,
        task_id=reminder.task_id,
        calendar_event_id=reminder.calendar_event_id,
        habit_id=reminder.habit_id,
        audio_file_id=reminder.audio_file_id,
        title=reminder.title,
        description=reminder.description,
        remind_at=next_remind_at,
        recurrence_type=reminder.recurrence_type,
        recurrence_rule_id=reminder.recurrence_rule_id,
        pre_reminder_offset=reminder.pre_reminder_offset,
        status=ReminderStatus.PENDING,
        snooze_count=0,
    )


@transaction.atomic
def snooze_reminder(reminder: Reminder, duration_minutes: int) -> Reminder:
    """
    Snoozes the current reminder by the specified number of minutes.
    """
    reminder.remind_at = timezone.now() + timedelta(minutes=duration_minutes)
    reminder.status = ReminderStatus.SNOOZED
    reminder.snooze_count += 1
    reminder.save()
    return reminder
