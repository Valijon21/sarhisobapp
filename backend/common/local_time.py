from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.utils import timezone

from accounts.models import DEFAULT_TIMEZONE


def user_timezone(user):
    profile = getattr(user, "profile", None)
    try:
        return ZoneInfo(getattr(profile, "timezone", None) or DEFAULT_TIMEZONE)
    except ZoneInfoNotFoundError:
        return ZoneInfo(DEFAULT_TIMEZONE)


def user_localdate(user):
    return timezone.localdate(timezone=user_timezone(user))
