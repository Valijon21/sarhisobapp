from django.urls import path

from ai_assistant.views import AIChatView, AIConfirmView

urlpatterns = [
    path("chat/", AIChatView.as_view(), name="ai_chat"),
    path("confirm/", AIConfirmView.as_view(), name="ai_confirm"),
]
