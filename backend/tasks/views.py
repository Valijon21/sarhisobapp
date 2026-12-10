import structlog
from django.db.models import Case, Count, IntegerField, Q, Value, When
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from common.pagination import OptionalPageNumberPagination

from tasks.models import Task, TaskAttachment, TaskStatus
from tasks.serializers import TaskAttachmentSerializer, TaskSerializer

logger = structlog.get_logger(__name__)


def cascade_task_status(task, new_status):
    subtasks = Task.objects.filter(parent=task)
    for subtask in subtasks:
        subtask.status = new_status
        subtask.save()
        cascade_task_status(subtask, new_status)


class TaskCreateView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        serializer = TaskSerializer(data=request.data, context={"request": request})
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        task = serializer.save(user=request.user)
        logger.info("Vazifa muvaffaqiyatli yaratildi", user=request.user.email, task_id=str(task.id))

        return Response(serializer.data, status=status.HTTP_201_CREATED)


class TaskUpdateView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def patch(self, request, pk):
        task = get_object_or_404(Task, id=pk, user=request.user)
        serializer = TaskSerializer(instance=task, data=request.data, context={"request": request}, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        updated_task = serializer.save()

        # Status cascading
        if "status" in request.data:
            new_status = request.data["status"]
            if new_status in [TaskStatus.COMPLETED, TaskStatus.SKIPPED]:
                cascade_task_status(updated_task, new_status)

        logger.info("Vazifa muvaffaqiyatli tahrirlandi", user=request.user.email, task_id=str(updated_task.id))
        return Response(serializer.data, status=status.HTTP_200_OK)


class TaskDeleteView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def delete(self, request, pk):
        task = get_object_or_404(Task, id=pk, user=request.user)
        task_id = str(task.id)
        task.delete()
        logger.info("Vazifa muvaffaqiyatli o'chirildi", user=request.user.email, task_id=task_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class TaskCompleteView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, pk):
        task = get_object_or_404(Task, id=pk, user=request.user)
        task.status = TaskStatus.COMPLETED
        task.save()

        # Cascade status to all child subtasks
        cascade_task_status(task, TaskStatus.COMPLETED)

        serializer = TaskSerializer(task, context={"request": request})
        logger.info("Vazifa muvaffaqiyatli yakunlandi", user=request.user.email, task_id=str(task.id))
        return Response(serializer.data, status=status.HTTP_200_OK)


class TaskListCreateView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        queryset = Task.objects.filter(user=request.user)

        # 1. Filtering by priority
        priority_filter = request.query_params.get("priority")
        if priority_filter:
            queryset = queryset.filter(priority=priority_filter)

        # 2. Filtering by category
        category_filter = request.query_params.get("category")
        if category_filter:
            queryset = queryset.filter(category__iexact=category_filter)

        # 3. Filtering by status
        status_filter = request.query_params.get("status")
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        # 4. Search filtering
        search_query = request.query_params.get("search")
        if search_query:
            queryset = queryset.filter(Q(title__icontains=search_query) | Q(description__icontains=search_query))

        # 5. Parent filtering
        parent_filter = request.query_params.get("parent")
        if parent_filter:
            if parent_filter.lower() in ["null", "none"]:
                queryset = queryset.filter(parent__isnull=True)
            else:
                queryset = queryset.filter(parent_id=parent_filter)

        # 4. Ordering
        ordering = request.query_params.get("ordering")
        if ordering in ["priority", "-priority"]:
            priority_order = Case(
                When(priority="low", then=Value(1)),
                When(priority="medium", then=Value(2)),
                When(priority="high", then=Value(3)),
                When(priority="urgent", then=Value(4)),
                output_field=IntegerField(),
            )
            queryset = queryset.annotate(priority_weight=priority_order)
            if ordering == "priority":
                queryset = queryset.order_by("priority_weight", "created_at")
            else:
                queryset = queryset.order_by("-priority_weight", "created_at")
        elif ordering in ["category", "-category"]:
            if ordering == "category":
                queryset = queryset.order_by("category", "created_at")
            else:
                queryset = queryset.order_by("-category", "created_at")
        elif ordering in ["status", "-status"]:
            status_order = Case(
                When(status="pending", then=Value(1)),
                When(status="in_progress", then=Value(2)),
                When(status="completed", then=Value(3)),
                When(status="skipped", then=Value(4)),
                When(status="overdue", then=Value(5)),
                output_field=IntegerField(),
            )
            queryset = queryset.annotate(status_weight=status_order)
            if ordering == "status":
                queryset = queryset.order_by("status_weight", "created_at")
            else:
                queryset = queryset.order_by("-status_weight", "created_at")
        else:
            # Default ordering
            queryset = queryset.order_by("created_at")

        queryset = queryset.annotate(
            subtasks_total=Count("subtasks"),
            completed_subtasks_total=Count("subtasks", filter=Q(subtasks__status=TaskStatus.COMPLETED)),
        ).prefetch_related("attachments")
        return OptionalPageNumberPagination().list_response(queryset, request, TaskSerializer)

    def post(self, request):
        serializer = TaskSerializer(data=request.data, context={"request": request})
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        task = serializer.save(user=request.user)
        logger.info("Vazifa muvaffaqiyatli yaratildi", user=request.user.email, task_id=str(task.id))

        return Response(serializer.data, status=status.HTTP_201_CREATED)


class TaskAttachmentUploadView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, task_id):
        task = get_object_or_404(Task, id=task_id, user=request.user)

        if "file" not in request.FILES:
            return Response({"file": "Fayl yuborilmadi."}, status=status.HTTP_400_BAD_REQUEST)

        file = request.FILES["file"]

        # Check size (10 MB = 10 * 1024 * 1024 bytes)
        if file.size > 10 * 1024 * 1024:
            return Response({"file": "Fayl hajmi 10 MB dan oshmasligi lozim."}, status=status.HTTP_400_BAD_REQUEST)

        attachment = TaskAttachment.objects.create(task=task, file=file, filename=file.name, file_size=file.size)

        logger.info(
            "Vazifaga fayl yuklandi", user=request.user.email, task_id=str(task.id), attachment_id=str(attachment.id)
        )

        serializer = TaskAttachmentSerializer(attachment)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class TaskAttachmentDeleteView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def delete(self, request, pk):
        attachment = get_object_or_404(TaskAttachment, id=pk, task__user=request.user)

        logger.info("Fayl o'chirilmoqda", user=request.user.email, attachment_id=str(attachment.id))
        attachment.delete()

        return Response(status=status.HTTP_204_NO_CONTENT)
