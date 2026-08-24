from django.urls import path

from ai_assistant.views import (
    AIChatView,
    AIConfirmView,
    AINaturalLanguageParseView,
    AIConversationListView,
    AIConversationDetailView,
)

urlpatterns = [
    path("chat/", AIChatView.as_view(), name="ai_chat"),
    path("confirm/", AIConfirmView.as_view(), name="ai_confirm"),
    path("parse/", AINaturalLanguageParseView.as_view(), name="ai_parse"),
    path("conversations/", AIConversationListView.as_view(), name="ai_conversations"),
    path("conversations/<uuid:conversation_id>/", AIConversationDetailView.as_view(), name="ai_conversation_detail"),
]

