from django.contrib import admin

from notifications.models import NotificationDelivery


@admin.register(NotificationDelivery)
class NotificationDeliveryAdmin(admin.ModelAdmin):
    list_display = ("id", "channel", "status", "attempts", "last_attempt", "provider_message_id")
    list_filter = ("channel", "status")
    search_fields = ("=id", "notification__user__email")
    list_select_related = ("notification",)

    def has_add_permission(self, request):  # noqa: ARG002
        return False

    def has_change_permission(self, request, obj=None):  # noqa: ARG002
        return False

    def has_delete_permission(self, request, obj=None):  # noqa: ARG002
        return False
