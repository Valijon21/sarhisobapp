from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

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
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

from django.urls import re_path
from django.views.static import serve

urlpatterns += [
    re_path(
        r"^media/(?P<path>.*)$",
        serve,
        {
            "document_root": settings.MEDIA_ROOT,
        },
    ),
]
