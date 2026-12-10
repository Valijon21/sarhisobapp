from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.utils import timezone


def user_timezone(user):
    profile = getattr(user, "profile", None)
    try:
        return ZoneInfo(getattr(profile, "timezone", None) or "UTC")
    except ZoneInfoNotFoundError:
        return ZoneInfo("UTC")


def user_localdate(user):
    return timezone.localdate(timezone=user_timezone(user))
