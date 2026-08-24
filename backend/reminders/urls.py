from django.urls import path

from reminders.views import (
    ReminderCompleteView,
    ReminderCreateView,
    ReminderDeleteView,
    ReminderDetailView,
    ReminderListCreateView,
    ReminderShareView,
    ReminderSnoozeView,
    ReminderUpdateView,
)

urlpatterns = [
    path("", ReminderListCreateView.as_view(), name="reminder_list_create"),
    path("create/", ReminderCreateView.as_view(), name="reminder_create"),
    path("<uuid:pk>/", ReminderDetailView.as_view(), name="reminder_detail"),
    path("<uuid:pk>/update/", ReminderUpdateView.as_view(), name="reminder_update"),
    path("<uuid:pk>/delete/", ReminderDeleteView.as_view(), name="reminder_delete"),
    path("<uuid:pk>/snooze/", ReminderSnoozeView.as_view(), name="reminder_snooze"),
    path("<uuid:pk>/complete/", ReminderCompleteView.as_view(), name="reminder_complete"),
    path("<uuid:pk>/share/", ReminderShareView.as_view(), name="reminder_share"),
]

