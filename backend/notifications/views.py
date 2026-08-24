import structlog
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from notifications.models import Notification
from notifications.serializers import NotificationSerializer

logger = structlog.get_logger(__name__)


class NotificationListView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        queryset = Notification.objects.filter(user=request.user)

        # Filter by read status
        is_read_param = request.query_params.get("is_read")
        if is_read_param is not None:
            is_read = is_read_param.lower() in ("true", "1")
            queryset = queryset.filter(is_read=is_read)

        serializer = NotificationSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class NotificationMarkReadView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, pk):
        notification = get_object_or_404(Notification, id=pk, user=request.user)
        notification.is_read = True
        notification.save(update_fields=["is_read"])

        logger.info(
            "Bildirishnoma o'qildi deb belgilandi", user=request.user.email, notification_id=str(notification.id)
        )

        serializer = NotificationSerializer(notification)
        return Response(serializer.data, status=status.HTTP_200_OK)


class NotificationMarkAllReadView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        # Update all unread notifications to read
        unread_count = Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)

        logger.info("Barcha bildirishnomalar o'qildi deb belgilandi", user=request.user.email, count=unread_count)

        return Response(
            {"message": f"Barcha unreads ({unread_count}) o'qildi deb belgilandi."}, status=status.HTTP_200_OK
        )
