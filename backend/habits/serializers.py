from rest_framework import serializers

from common.local_time import user_localdate
from habits.models import Habit, HabitCompletion
from habits.services import current_streak


class HabitCompletionSerializer(serializers.ModelSerializer):
    class Meta:
        model = HabitCompletion
        fields = ("id", "completed_date", "created_at")
        read_only_fields = ("id", "created_at")


class HabitSerializer(serializers.ModelSerializer):
    streak_count = serializers.SerializerMethodField()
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

    def get_streak_count(self, obj):
        last_completed = max((completion.completed_date for completion in obj.completions.all()), default=None)
        return current_streak(obj, last_completed, self.local_today(obj))

    def get_completed_today(self, obj):
        today = self.local_today(obj)
        return any(completion.completed_date == today for completion in obj.completions.all())

    def local_today(self, obj):
        return user_localdate(self.context["request"].user if "request" in self.context else obj.user)
