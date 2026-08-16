from django.urls import path

from dashboard.views import TodayDashboardView, UpcomingDashboardView

urlpatterns = [
    path("today/", TodayDashboardView.as_view(), name="dashboard-today"),
    path("upcoming/", UpcomingDashboardView.as_view(), name="dashboard-upcoming"),
]
