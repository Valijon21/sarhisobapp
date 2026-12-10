from rest_framework import permissions, viewsets

from calendar_events.models import CalendarEvent
from calendar_events.serializers import CalendarEventSerializer
from common.pagination import OptionalPageNumberPagination


class CalendarEventViewSet(viewsets.ModelViewSet):
    serializer_class = CalendarEventSerializer
    permission_classes = (permissions.IsAuthenticated,)
    pagination_class = OptionalPageNumberPagination

    def get_queryset(self):
        # Scope calendar events to the authenticated user
        return CalendarEvent.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
