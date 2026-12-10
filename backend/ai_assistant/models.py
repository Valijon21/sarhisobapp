from django.contrib.auth import get_user_model
from django.db import models

from common.models import UUIDModel

User = get_user_model()


class AIConversation(UUIDModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="ai_conversations")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ai_conversation"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Conversation {self.id} for {self.user.username}"


class AIMessage(UUIDModel):
    class SenderType(models.TextChoices):
        USER = "user", "User"
        ASSISTANT = "assistant", "Assistant"

    conversation = models.ForeignKey(AIConversation, on_delete=models.CASCADE, related_name="messages")
    sender = models.CharField(max_length=20, choices=SenderType.choices)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ai_message"
        ordering = ["created_at"]

    def __str__(self):
        return f"[{self.sender}] {self.text[:30]}"


class AIActionProposal(UUIDModel):
    conversation = models.ForeignKey(AIConversation, on_delete=models.CASCADE)
    intent = models.CharField(max_length=40)
    entities = models.JSONField(default=dict)
    result = models.TextField(null=True, blank=True)
