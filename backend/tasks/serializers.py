from rest_framework import serializers

from tasks.models import Task, TaskAttachment


class TaskAttachmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaskAttachment
        fields = ("id", "file", "filename", "file_size", "created_at")


class TaskSerializer(serializers.ModelSerializer):
    subtasks_count = serializers.SerializerMethodField()
    completed_subtasks_count = serializers.SerializerMethodField()
    attachments = TaskAttachmentSerializer(many=True, read_only=True)

    class Meta:
        model = Task
        fields = (
            "id",
            "title",
            "description",
            "priority",
            "status",
            "category",
            "due_at",
            "estimated_duration",
            "parent",
            "subtasks_count",
            "completed_subtasks_count",
            "attachments",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "subtasks_count",
            "completed_subtasks_count",
            "attachments",
            "created_at",
            "updated_at",
        )

    def get_subtasks_count(self, obj):
        if hasattr(obj, "subtasks_total"):
            return obj.subtasks_total
        return obj.subtasks.count()

    def get_completed_subtasks_count(self, obj):
        if hasattr(obj, "completed_subtasks_total"):
            return obj.completed_subtasks_total
        return obj.subtasks.filter(status="completed").count()

    def validate_description(self, value):
        if value and len(value) > 5000:
            raise serializers.ValidationError("Tavsif uzunligi 5000 ta belgidan oshmasligi lozim.")
        return value

    def validate_parent(self, value):
        if value is not None:
            user = self.context["request"].user
            if value.user != user:
                raise serializers.ValidationError("Vazifa topilmadi yoki sizda ruxsat yo'q.")
        return value

    def validate(self, attrs):
        parent = attrs.get("parent")
        if parent is not None and self.instance is not None:
            if parent.id == self.instance.id:
                raise serializers.ValidationError({"parent": "Vazifa o'z-o'ziga parent bo'la olmaydi."})
            current = parent
            while current is not None:
                if current.id == self.instance.id:
                    raise serializers.ValidationError(
                        {"parent": "Siklik bog'liqlik aniqlandi. Subtask asosiy vazifaga parent bo'la olmaydi."}
                    )
                current = current.parent
        return attrs
