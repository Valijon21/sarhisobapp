import structlog
from django.conf import settings
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import UserSession
from common.pagination import OptionalPageNumberPagination
from notifications.browser_push import browser_push_configured, valid_push_endpoint
from notifications.models import BrowserPushSubscription, Notification
from notifications.serializers import NotificationSerializer

logger = structlog.get_logger(__name__)


class PushSubscriptionKeys(serializers.Serializer):
    p256dh = serializers.RegexField(r"\A[A-Za-z0-9_-]{87}=?\Z")
    auth = serializers.RegexField(r"\A[A-Za-z0-9_-]{22}={0,2}\Z")


class PushSubscriptionSerializer(serializers.Serializer):
    endpoint = serializers.URLField(max_length=500)
    keys = PushSubscriptionKeys()

    def validate_endpoint(self, value):
        if not valid_push_endpoint(value):
            raise serializers.ValidationError("Brauzerning push xizmati qo'llab-quvvatlanmaydi.")
        return value


class BrowserPushView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, _request):
        return Response({"public_key": settings.WEB_PUSH_PUBLIC_KEY if browser_push_configured() else None})

    @transaction.atomic
    def post(self, request):
        if not browser_push_configured():
            return Response({"error": "Brauzer push sozlanmagan."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        serializer = PushSubscriptionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        session_id = request.auth.get("session_id") if request.auth else None
        session = get_object_or_404(
            UserSession.objects.select_for_update(), pk=session_id, user=request.user, is_active=True
        )
        endpoint = data["endpoint"]
        subscriptions = BrowserPushSubscription.objects.select_for_update()
        existing = subscriptions.filter(endpoint=endpoint).first()
        if existing and (existing.auth != data["keys"]["auth"] or existing.p256dh != data["keys"]["p256dh"]):
            raise serializers.ValidationError({"endpoint": "Brauzer push obunasi mos kelmadi."})
        BrowserPushSubscription.objects.filter(session=session).exclude(endpoint=endpoint).delete()
        if existing:
            existing.session = session
            existing.save(update_fields=["session"])
        else:
            BrowserPushSubscription.objects.create(endpoint=endpoint, session=session, **data["keys"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class NotificationListView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        queryset = Notification.objects.filter(user=request.user, show_in_app=True).prefetch_related("deliveries")

        # Filter by read status
        is_read_param = request.query_params.get("is_read")
        if is_read_param is not None:
            is_read = is_read_param.lower() in ("true", "1")
            queryset = queryset.filter(is_read=is_read)

        return OptionalPageNumberPagination().list_response(queryset, request, NotificationSerializer)


class NotificationUnreadCountView(APIView):
    permission_classes = (permissions.IsAuthenticated,)
    throttle_classes = ()  # polled every 2 minutes; a tab left open used up the user's daily request limit

    def get(self, request):
        count = Notification.objects.filter(user=request.user, show_in_app=True, is_read=False).count()
        response = Response({"unread_count": count})
        response["Cache-Control"] = "private, no-store"
        return response


class NotificationMarkReadView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, pk):
        notification = get_object_or_404(Notification, id=pk, user=request.user, show_in_app=True)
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
        unread_count = Notification.objects.filter(user=request.user, show_in_app=True, is_read=False).update(
            is_read=True
        )

        logger.info("Barcha bildirishnomalar o'qildi deb belgilandi", user=request.user.email, count=unread_count)

        return Response(
            {"message": f"Barcha unreads ({unread_count}) o'qildi deb belgilandi."}, status=status.HTTP_200_OK
        )
