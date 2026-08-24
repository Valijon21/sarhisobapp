import datetime

from django.utils import timezone
from rest_framework import serializers

from habits.models import Habit, HabitCompletion



class HabitCompletionSerializer(serializers.ModelSerializer):
    class Meta:
        model = HabitCompletion
        fields = ("id", "completed_date", "created_at")
        read_only_fields = ("id", "created_at")


class HabitSerializer(serializers.ModelSerializer):
    completed_today = serializers.SerializerMethodField()
    completions = HabitCompletionSerializer(many=True, read_only=True)

    class Meta:
        model = Habit
        fields = (
            "id",
            "title",
            "description",
            "recurrence_type",
            "streak_count",
            "completed_today",
            "completions",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def get_completed_today(self, obj):
        # We can dynamically get local date or fallback to default date.today()
        # In a real environment we could use timezone.localdate()
        today = timezone.localdate()
        return obj.completions.filter(completed_date=today).exists()
