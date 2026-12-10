from rest_framework import serializers

from common.local_time import user_localdate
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
        user = self.context["request"].user if "request" in self.context else obj.user
        today = user_localdate(user)
        return any(completion.completed_date == today for completion in obj.completions.all())
