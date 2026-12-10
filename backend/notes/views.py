from django.core.exceptions import ValidationError
from django.db import models
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from common.pagination import OptionalPageNumberPagination
from notes.models import MediaAsset, Note
from notes.serializers import MediaAssetSerializer, NoteSerializer


class NoteViewSet(viewsets.ModelViewSet):
    serializer_class = NoteSerializer
    permission_classes = (permissions.IsAuthenticated,)
    pagination_class = OptionalPageNumberPagination

    def get_queryset(self):
        queryset = Note.objects.filter(user=self.request.user).prefetch_related(
            models.Prefetch("media_assets", queryset=MediaAsset.objects.filter(user=self.request.user))
        )
        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(models.Q(title__icontains=search) | models.Q(content__icontains=search))
        return queryset

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=["post"], url_path="upload-audio")
    def upload_audio(self, request, pk=None):
        note = self.get_object()
        file_obj = request.FILES.get("file")
        if not file_obj:
            return Response(
                {"error": "Fayl yuklanmadi ('file' kaliti kutilmoqda)."}, status=status.HTTP_400_BAD_REQUEST
            )

        # File size and mime type constraints (max 10MB, must be sound file type)
        MAX_SIZE = 10 * 1024 * 1024
        if file_obj.size > MAX_SIZE:
            return Response({"error": "Fayl hajmi 10 MB dan oshmasligi kerak."}, status=status.HTTP_400_BAD_REQUEST)

        import os

        allowed_extensions = {".wav", ".mp3", ".m4a", ".webm", ".ogg", ".aac", ".mp4", ".caf"}
        ext = os.path.splitext(file_obj.name)[1].lower()
        c_type = file_obj.content_type or ""
        if (ext not in allowed_extensions) or (not c_type.startswith("audio/")):
            return Response(
                {"error": "Ruxsat etilmagan fayl turi. Faqat audio fayllar ruxsat etiladi."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        duration_str = request.data.get("duration")
        duration = None
        if duration_str:
            try:
                import datetime

                duration = datetime.timedelta(seconds=float(duration_str))
            except ValueError:
                pass

        media_asset = MediaAsset.objects.create(
            user=request.user,
            note=note,
            file=file_obj,
            file_type=file_obj.content_type or "audio/wav",
            duration=duration,
        )

        serializer = MediaAssetSerializer(media_asset, context={"request": request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class MediaAssetViewSet(viewsets.ModelViewSet):
    serializer_class = MediaAssetSerializer
    permission_classes = (permissions.IsAuthenticated,)
    pagination_class = OptionalPageNumberPagination

    def get_queryset(self):
        return MediaAsset.objects.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        note = None
        note_id = request.data.get("note_id")
        if note_id:
            try:
                note = Note.objects.get(pk=note_id, user=request.user)
            except (Note.DoesNotExist, ValidationError):
                return Response({"note_id": "Qayd topilmadi."}, status=status.HTTP_400_BAD_REQUEST)

        file_obj = request.FILES.get("file")
        if not file_obj:
            return Response(
                {"error": "Fayl yuklanmadi ('file' kaliti kutilmoqda)."}, status=status.HTTP_400_BAD_REQUEST
            )

        MAX_SIZE = 10 * 1024 * 1024
        if file_obj.size > MAX_SIZE:
            return Response({"error": "Fayl hajmi 10 MB dan oshmasligi kerak."}, status=status.HTTP_400_BAD_REQUEST)

        import os

        allowed_extensions = {".wav", ".mp3", ".m4a", ".webm", ".ogg", ".aac", ".mp4", ".caf"}
        ext = os.path.splitext(file_obj.name)[1].lower()
        c_type = file_obj.content_type or ""
        if (ext not in allowed_extensions) or (not c_type.startswith("audio/")):
            return Response(
                {"error": "Ruxsat etilmagan fayl turi. Faqat audio fayllar ruxsat etiladi."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        duration_str = request.data.get("duration")
        duration = None
        if duration_str:
            try:
                import datetime

                duration = datetime.timedelta(seconds=float(duration_str))
            except ValueError:
                pass

        media_asset = MediaAsset.objects.create(
            user=request.user,
            note=note,
            file=file_obj,
            file_type=file_obj.content_type or "audio/wav",
            duration=duration,
        )

        serializer = self.get_serializer(media_asset)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

