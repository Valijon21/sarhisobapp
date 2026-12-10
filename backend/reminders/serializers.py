from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from notes.models import MediaAsset
from notes.serializers import MediaAssetSerializer
from reminders.models import RecurrenceRule, RecurrenceType, Reminder


class RecurrenceRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecurrenceRule
        fields = (
            "id",
            "recurrence_type",
            "interval",
            "days_of_week",
            "day_of_month",
            "month_of_year",
            "end_datetime",
            "end_count",
        )
        read_only_fields = ("id",)

    def validate_interval(self, value):
        if value <= 0:
            raise serializers.ValidationError("Interval noldan katta bo'lishi lozim.")
        return value

    def validate_days_of_week(self, value):
        if value:
            # check they are comma separated integers 0-6
            for d in value.split(","):
                d_strip = d.strip()
                if not d_strip.isdigit() or not (0 <= int(d_strip) <= 6):
                    raise serializers.ValidationError(
                        "Hafta kunlari 0 va 6 oralig'idagi raqamlar bo'lishi lozim (0=Dushanba, 6=Yakshanba)."
                    )
        return value

    def validate_day_of_month(self, value):
        if value is not None and not (1 <= value <= 31):
            raise serializers.ValidationError("Oy kuni 1 va 31 oralig'da bo'lishi lozim.")
        return value

    def validate_month_of_year(self, value):
        if value is not None and not (1 <= value <= 12):
            raise serializers.ValidationError("Oy raqami 1 va 12 oralig'ida bo'lishi lozim.")
        return value


class ReminderSerializer(serializers.ModelSerializer):
    remind_at = serializers.DateTimeField(required=False)
    recurrence_rule = RecurrenceRuleSerializer(required=False, allow_null=True)
    pre_reminder_offset = serializers.DurationField(required=False, allow_null=True)
    audio_file = serializers.PrimaryKeyRelatedField(
        queryset=MediaAsset.objects.all(), required=False, allow_null=True
    )
    audio_file_detail = serializers.SerializerMethodField()

    class Meta:
        model = Reminder
        fields = (
            "id",
            "title",
            "description",
            "remind_at",
            "recurrence_type",
            "recurrence_rule",
            "pre_reminder_offset",
            "audio_file",
            "audio_file_detail",
            "snooze_count",
            "status",
            "task",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "snooze_count", "created_at", "updated_at")

    def validate(self, attrs):
        instance = self.instance
        task = attrs.get("task", instance.task if instance else None)
        offset = attrs.get("pre_reminder_offset", instance.pre_reminder_offset if instance else None)
        remind_at = attrs.get("remind_at", instance.remind_at if instance else None)

        if offset and not task:
            raise serializers.ValidationError(
                {"pre_reminder_offset": "Offset faqat vazifa biriktirilganda ishlatilishi mumkin."}
            )

        if task and offset:
            if not task.due_at:
                raise serializers.ValidationError(
                    {"task": "Vazifaning muddat (due_at) ko'rsatilmagan, offset hisoblab bo'lmaydi."}
                )
            attrs["remind_at"] = task.due_at - offset
        elif not remind_at:
            raise serializers.ValidationError({"remind_at": "Eslatish vaqti ko'rsatilishi shart."})

        # Check remind_at is in the future if it is being changed or newly created
        new_remind_at = attrs.get("remind_at")
        if new_remind_at:
            original_remind_at = instance.remind_at if instance else None
            if original_remind_at is None or new_remind_at != original_remind_at:
                # Include a 1-minute tolerance for network lag & clock drift
                if new_remind_at < timezone.now() - timedelta(minutes=1):
                    raise serializers.ValidationError({"remind_at": "Eslatish vaqti kelajakda bo'lishi lozim."})

        return attrs

    def validate_task(self, value):
        if value is not None:
            user = self.context["request"].user
            if value.user != user:
                raise serializers.ValidationError("Vazifa topilmadi yoki sizda ruxsat yo'q.")
        return value

    def validate_audio_file(self, value):
        if value is not None and value.user_id != self.context["request"].user.id:
            raise serializers.ValidationError("Audio fayl topilmadi yoki sizda ruxsat yo'q.")
        return value

    def get_audio_file_detail(self, reminder):
        if reminder.audio_file and reminder.audio_file.user_id == reminder.user_id:
            return MediaAssetSerializer(reminder.audio_file, context=self.context).data
        return None

    @transaction.atomic
    def create(self, validated_data):
        user = self.context["request"].user
        recurrence_rule_data = validated_data.pop("recurrence_rule", None)

        if recurrence_rule_data:
            # Determine recurrence_type from the rule
            rule_type = recurrence_rule_data.get("recurrence_type", RecurrenceType.ONE_TIME)
            validated_data["recurrence_type"] = rule_type

            # Create rule under user
            rule = RecurrenceRule.objects.create(user=user, **recurrence_rule_data)
            validated_data["recurrence_rule"] = rule
        elif validated_data.get("recurrence_type", RecurrenceType.ONE_TIME) != RecurrenceType.ONE_TIME:
            # Automatically create a default recurrence rule if type is not one_time
            rule = RecurrenceRule.objects.create(user=user, recurrence_type=validated_data["recurrence_type"])
            validated_data["recurrence_rule"] = rule

        # Ensure user is included and not duplicated
        validated_data["user"] = user
        reminder = Reminder.objects.create(**validated_data)
        return reminder

    @transaction.atomic
    def update(self, instance, validated_data):
        user = self.context["request"].user
        remove_recurrence = "recurrence_rule" in validated_data and validated_data["recurrence_rule"] is None
        recurrence_rule_data = validated_data.pop("recurrence_rule", None)

        if recurrence_rule_data is not None:
            if instance.recurrence_rule:
                # Update existing rule
                for attr, val in recurrence_rule_data.items():
                    setattr(instance.recurrence_rule, attr, val)
                instance.recurrence_rule.save()
            else:
                # Create a new rule
                rule = RecurrenceRule.objects.create(user=user, **recurrence_rule_data)
                instance.recurrence_rule = rule

            instance.recurrence_type = instance.recurrence_rule.recurrence_type
        elif remove_recurrence:
            instance.recurrence_rule = None
            validated_data["recurrence_type"] = RecurrenceType.ONE_TIME

        # Update remaining fields
        for attr, val in validated_data.items():
            setattr(instance, attr, val)

        instance.save()
        return instance
