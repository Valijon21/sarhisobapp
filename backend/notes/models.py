from django.contrib.auth import get_user_model
from django.db import models

from common.models import UUIDModel

User = get_user_model()


class Note(UUIDModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notes")
    title = models.CharField(max_length=255)
    content = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "note"
        ordering = ["-updated_at"]

    def __str__(self):
        return self.title


class MediaAsset(UUIDModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="media_assets")
    note = models.ForeignKey(Note, on_delete=models.CASCADE, related_name="media_assets", null=True, blank=True)
    file = models.FileField(upload_to="media_assets/%Y/%m/%d/")
    file_type = models.CharField(max_length=50, default="audio/wav")
    duration = models.DurationField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "media_asset"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.file.name} ({self.file_type})"


import os
from django.db.models.signals import post_delete
from django.dispatch import receiver


@receiver(post_delete, sender=MediaAsset)
def auto_delete_file_on_delete(sender, instance, **kwargs):
    """
    Deletes physical file from filesystem when corresponding `MediaAsset` object is deleted.
    """
    if instance.file:
        try:
            if os.path.isfile(instance.file.path):
                os.remove(instance.file.path)
        except (ValueError, OSError):
            pass

