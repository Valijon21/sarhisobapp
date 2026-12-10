from django.urls import path

from reminders.views import (
    ReminderCompleteView,
    ReminderDetailView,
    ReminderListCreateView,
    ReminderSnoozeView,
)

urlpatterns = [
    path("", ReminderListCreateView.as_view(), name="reminder_list_create"),
    path("<uuid:pk>/", ReminderDetailView.as_view(), name="reminder_detail"),
    path("<uuid:pk>/snooze/", ReminderSnoozeView.as_view(), name="reminder_snooze"),
    path("<uuid:pk>/complete/", ReminderCompleteView.as_view(), name="reminder_complete"),
]

