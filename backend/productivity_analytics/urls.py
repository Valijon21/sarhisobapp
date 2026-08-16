from django.urls import path

from productivity_analytics.views import ProductivityStatsView

urlpatterns = [
    path("stats/", ProductivityStatsView.as_view(), name="productivity_stats"),
]
