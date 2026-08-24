import structlog
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from reminders.models import Reminder, ReminderStatus
from reminders.serializers import ReminderSerializer
from reminders.services import snooze_reminder, trigger_reminder_occurrence

logger = structlog.get_logger(__name__)


class ReminderListCreateView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        from django.db.models import Q

        queryset = Reminder.objects.filter(Q(user=request.user) | Q(shares__shared_with=request.user)).distinct()

        # Filter by status
        status_filter = request.query_params.get("status")
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        # Filter by task
        task_filter = request.query_params.get("task")
        if task_filter:
            queryset = queryset.filter(task_id=task_filter)

        serializer = ReminderSerializer(queryset, many=True, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)


    def post(self, request):
        serializer = ReminderSerializer(data=request.data, context={"request": request})
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        reminder = serializer.save(user=request.user)
        logger.info("Eslatma yaratildi via ListCreateView", user=request.user.email, reminder_id=str(reminder.id))

        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ReminderCreateView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        serializer = ReminderSerializer(data=request.data, context={"request": request})
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        reminder = serializer.save(user=request.user)
        logger.info("Eslatma yaratildi", user=request.user.email, reminder_id=str(reminder.id))

        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ReminderDetailView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request, pk):
        reminder = get_object_or_404(Reminder, id=pk, user=request.user)
        serializer = ReminderSerializer(reminder, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)

    def patch(self, request, pk):
        reminder = get_object_or_404(Reminder, id=pk, user=request.user)
        serializer = ReminderSerializer(reminder, data=request.data, partial=True, context={"request": request})
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        reminder = serializer.save()
        logger.info("Eslatma tahrirlandi via DetailView", user=request.user.email, reminder_id=str(reminder.id))
        return Response(serializer.data, status=status.HTTP_200_OK)

    def delete(self, request, pk):
        reminder = get_object_or_404(Reminder, id=pk, user=request.user)
        logger.info("Eslatma o'chirilmoqda via DetailView", user=request.user.email, reminder_id=str(reminder.id))
        reminder.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ReminderUpdateView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def patch(self, request, pk):
        reminder = get_object_or_404(Reminder, id=pk, user=request.user)
        serializer = ReminderSerializer(reminder, data=request.data, partial=True, context={"request": request})
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        reminder = serializer.save()
        logger.info("Eslatma tahrirlandi", user=request.user.email, reminder_id=str(reminder.id))
        return Response(serializer.data, status=status.HTTP_200_OK)


class ReminderDeleteView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def delete(self, request, pk):
        reminder = get_object_or_404(Reminder, id=pk, user=request.user)
        logger.info("Eslatma o'chirilmoqda", user=request.user.email, reminder_id=str(reminder.id))
        reminder.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ReminderSnoozeView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, pk):
        reminder = get_object_or_404(Reminder, id=pk, user=request.user)
        duration_minutes = request.data.get("duration_minutes", 15)

        try:
            duration_minutes = int(duration_minutes)
        except (ValueError, TypeError):
            return Response(
                {"error": {"code": "VALIDATION_ERROR", "message": "duration_minutes butun son bo'lishi lozim."}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if duration_minutes <= 0:
            return Response(
                {"error": {"code": "VALIDATION_ERROR", "message": "duration_minutes 0 dan katta bo'lishi lozim."}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        snoozed_reminder = snooze_reminder(reminder, duration_minutes)
        logger.info(
            "Eslatma kechiktirildi (snoozed)",
            user=request.user.email,
            reminder_id=str(snoozed_reminder.id),
            minutes=duration_minutes,
        )

        serializer = ReminderSerializer(snoozed_reminder, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)


class ReminderCompleteView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, pk):
        reminder = get_object_or_404(Reminder, id=pk, user=request.user)

        if reminder.status == ReminderStatus.SENT:
            return Response(
                {"error": {"code": "INVALID_STATE", "message": "Ushbu eslatma allaqachon yakunlangan."}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        next_reminder = trigger_reminder_occurrence(reminder)
        logger.info(
            "Eslatma yakunlandi",
            user=request.user.email,
            reminder_id=str(reminder.id),
            next_reminder_id=str(next_reminder.id) if next_reminder else None,
        )

        res_data = {
            "current": ReminderSerializer(reminder, context={"request": request}).data,
            "next": ReminderSerializer(next_reminder, context={"request": request}).data if next_reminder else None,
        }
        return Response(res_data, status=status.HTTP_200_OK)


class ReminderShareView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, pk):
        from django.contrib.auth import get_user_model
        from reminders.models import ReminderShare

        User = get_user_model()
        reminder = get_object_or_404(Reminder, id=pk, user=request.user)
        email = request.data.get("email", "").strip()

        if not email:
            return Response({"error": "Foydalanuvchi emaili kiritilmadi."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            target_user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({"error": f"'{email}' pochtali foydalanuvchi topilmadi."}, status=status.HTTP_404_NOT_FOUND)

        if target_user == request.user:
            return Response({"error": "Eslatmani o'zingizga ulasha olmaysiz."}, status=status.HTTP_400_BAD_REQUEST)

        share, created = ReminderShare.objects.get_or_create(
            reminder=reminder, shared_with=target_user, defaults={"shared_by": request.user}
        )

        return Response(
            {"message": f"Eslatma {target_user.email} bilan muvaffaqiyatli ulashildi!"},
            status=status.HTTP_200_OK,
        )

