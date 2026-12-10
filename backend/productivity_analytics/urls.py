from django.urls import path

from productivity_analytics.views import ProductivityStatsView, AIProductivityInsightsView

urlpatterns = [
    path("stats/", ProductivityStatsView.as_view(), name="productivity_stats"),
    path("ai-insights/", AIProductivityInsightsView.as_view(), name="productivity_ai_insights"),
]
