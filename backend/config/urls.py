from django.contrib import admin
from django.urls import include, path, re_path

from common.media import PrivateMediaView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    path("api/v1/tasks/", include("tasks.urls")),
    path("api/v1/reminders/", include("reminders.urls")),
    path("api/v1/notifications/", include("notifications.urls")),
    path("api/v1/calendar-events/", include("calendar_events.urls")),
    path("api/v1/habits/", include("habits.urls")),
    path("api/v1/dashboard/", include("dashboard.urls")),
    path("api/v1/notes/", include("notes.urls")),
    path("api/v1/ai/", include("ai_assistant.urls")),
    path("api/v1/voice/", include("voice_services.urls")),
    path("api/v1/search/", include("search.urls")),
    path("api/v1/analytics/", include("productivity_analytics.urls")),
    re_path(r"^media/(?P<path>.+)$", PrivateMediaView.as_view(), name="private-media"),
]

