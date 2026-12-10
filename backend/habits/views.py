import datetime

from common.local_time import user_localdate
from common.pagination import OptionalPageNumberPagination

from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from habits.models import Habit
from habits.serializers import HabitSerializer
from habits.services import record_habit_completion, remove_habit_completion


class HabitViewSet(viewsets.ModelViewSet):
    serializer_class = HabitSerializer
    permission_classes = (permissions.IsAuthenticated,)
    pagination_class = OptionalPageNumberPagination

    def get_queryset(self):
        habits = Habit.objects.filter(user=self.request.user)
        return habits.prefetch_related("completions") if self.action == "list" else habits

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
            completed_date = user_localdate(request.user)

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
            completed_date = user_localdate(request.user)

        remove_habit_completion(habit, completed_date)
        serializer = self.get_serializer(habit)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["get"], url_path="heatmap")
    def heatmap(self, request):
        from django.db.models import Count
        from habits.models import HabitCompletion

        today = user_localdate(request.user)
        start_date = today - datetime.timedelta(days=365)

        completions = (
            HabitCompletion.objects.filter(habit__user=request.user, completed_date__gte=start_date)
            .values("completed_date")
            .annotate(count=Count("id"))
        )

        counts_by_date = {c["completed_date"].strftime("%Y-%m-%d"): c["count"] for c in completions}

        result = []
        curr = start_date
        total_completions = 0
        current_streak = 0

        while curr <= today:
            d_str = curr.strftime("%Y-%m-%d")
            cnt = counts_by_date.get(d_str, 0)
            total_completions += cnt

            if cnt > 0:
                level = 1 if cnt == 1 else (2 if cnt == 2 else (3 if cnt == 3 else 4))
                current_streak += 1
            else:
                level = 0
                if curr != today:  # Don't break streak for today if not yet completed
                    current_streak = 0

            result.append({"date": d_str, "count": cnt, "level": level})
            curr += datetime.timedelta(days=1)

        return Response(
            {
                "heatmap": result,
                "total_completions": total_completions,
                "current_streak": current_streak,
            },
            status=status.HTTP_200_OK,
        )

