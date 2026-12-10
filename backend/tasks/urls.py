from django.urls import path

from tasks.views import (
    TaskAttachmentDeleteView,
    TaskAttachmentUploadView,
    TaskCompleteView,
    TaskDeleteView,
    TaskListCreateView,
    TaskUpdateView,
)

urlpatterns = [
    path("", TaskListCreateView.as_view(), name="task_list_create"),
    path("<uuid:pk>/update/", TaskUpdateView.as_view(), name="task_update"),
    path("<uuid:pk>/delete/", TaskDeleteView.as_view(), name="task_delete"),
    path("<uuid:pk>/complete/", TaskCompleteView.as_view(), name="task_complete"),
    path("<uuid:task_id>/attachments/upload/", TaskAttachmentUploadView.as_view(), name="task_attachment_upload"),
    path("attachments/<uuid:pk>/", TaskAttachmentDeleteView.as_view(), name="task_attachment_delete"),
]
