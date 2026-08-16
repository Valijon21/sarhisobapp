from rest_framework import serializers

from notifications.models import Notification, NotificationDelivery


class NotificationDeliverySerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationDelivery
        fields = ("id", "channel", "status", "attempts", "last_attempt", "error_message")


class NotificationSerializer(serializers.ModelSerializer):
    deliveries = NotificationDeliverySerializer(many=True, read_only=True)

    class Meta:
        model = Notification
        fields = ("id", "title", "message", "is_read", "created_at", "deliveries")
        read_only_fields = ("id", "title", "message", "created_at", "deliveries")
