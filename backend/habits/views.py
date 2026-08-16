import datetime

from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from habits.models import Habit
from habits.serializers import HabitSerializer
from habits.services import record_habit_completion, remove_habit_completion


class HabitViewSet(viewsets.ModelViewSet):
    serializer_class = HabitSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        return Habit.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=["post"], url_path="complete")
    def complete(self, request, pk=None):
        habit = self.get_object()
        date_str = request.data.get("date")
        if date_str:
            try:
                completed_date = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
            except ValueError:
                return Response(
                    {"error": "Noto'g'ri sana formati, YYYY-MM-DD ko'rinishida bo'lishi kerak."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            completed_date = datetime.date.today()

        record_habit_completion(habit, completed_date)
        serializer = self.get_serializer(habit)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"], url_path="uncomplete")
    def uncomplete(self, request, pk=None):
        habit = self.get_object()
        date_str = request.data.get("date")
        if date_str:
            try:
                completed_date = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
            except ValueError:
                return Response(
                    {"error": "Noto'g'ri sana formati, YYYY-MM-DD ko'rinishida bo'lishi kerak."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            completed_date = datetime.date.today()

        remove_habit_completion(habit, completed_date)
        serializer = self.get_serializer(habit)
        return Response(serializer.data, status=status.HTTP_200_OK)
