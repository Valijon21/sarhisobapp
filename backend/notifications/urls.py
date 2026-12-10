from django.urls import path

from notifications.views import (
    BrowserPushView,
    NotificationListView,
    NotificationMarkAllReadView,
    NotificationMarkReadView,
    NotificationUnreadCountView,
)

urlpatterns = [
    path("", NotificationListView.as_view(), name="notification_list"),
    path("unread-count/", NotificationUnreadCountView.as_view(), name="notification_unread_count"),
    path("browser-push/", BrowserPushView.as_view(), name="notification_browser_push"),
    path("<uuid:pk>/read/", NotificationMarkReadView.as_view(), name="notification_mark_read"),
    path("read-all/", NotificationMarkAllReadView.as_view(), name="notification_mark_all_read"),
]
