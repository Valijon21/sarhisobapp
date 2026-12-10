from django.contrib.auth import get_user_model
from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver

from common.models import UUIDModel

User = get_user_model()


class TaskPriority(models.TextChoices):
    LOW = "low", "Low"
    MEDIUM = "medium", "Medium"
    HIGH = "high", "High"
    URGENT = "urgent", "Urgent"


class TaskStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    IN_PROGRESS = "in_progress", "In Progress"
    COMPLETED = "completed", "Completed"
    SKIPPED = "skipped", "Skipped"
    OVERDUE = "overdue", "Overdue"


class Task(UUIDModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="tasks")
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    priority = models.CharField(max_length=10, choices=TaskPriority.choices, default=TaskPriority.MEDIUM, db_index=True)
    status = models.CharField(max_length=15, choices=TaskStatus.choices, default=TaskStatus.PENDING, db_index=True)
    category = models.CharField(max_length=100, blank=True, null=True, db_index=True)
    due_at = models.DateTimeField(blank=True, null=True, db_index=True)
    estimated_duration = models.DurationField(blank=True, null=True)
    parent = models.ForeignKey("self", on_delete=models.CASCADE, null=True, blank=True, related_name="subtasks")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "task"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class TaskAttachment(UUIDModel):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="attachments")
    file = models.FileField(upload_to="attachments/%Y/%m/%d/")
    filename = models.CharField(max_length=255)
    file_size = models.PositiveIntegerField(help_text="File size in bytes")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "task_attachment"
        ordering = ["-created_at"]

    def __str__(self):
        return self.filename


@receiver(post_delete, sender=TaskAttachment)
def delete_attachment_file(sender, instance, **kwargs):
    # A model delete() override does not run on cascades (task or user deleted), leaving files on disk.
    if instance.file:
        instance.file.delete(save=False)
