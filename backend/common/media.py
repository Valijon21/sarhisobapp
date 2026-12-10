from pathlib import PurePosixPath

from django.db.models import F, Q
from django.http import FileResponse, Http404
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from notes.models import MediaAsset
from tasks.models import TaskAttachment


AUDIO_TYPES = {
    ".aac": "audio/aac",
    ".caf": "audio/x-caf",
    ".m4a": "audio/mp4",
    ".mp3": "audio/mpeg",
    ".mp4": "audio/mp4",
    ".ogg": "audio/ogg",
    ".wav": "audio/wav",
    ".webm": "audio/webm",
}


class PrivateMediaView(APIView):
    permission_classes = (IsAuthenticated,)

    def perform_content_negotiation(self, request, force=False):
        # The file determines its content type. Keep a renderer for permission errors.
        return super().perform_content_negotiation(request, force=True)

    def get(self, request, path):
        filename = PurePosixPath(path).name
        attachment = TaskAttachment.objects.filter(file=path, task__user=request.user).first()
        if attachment:
            return self.open_file(attachment.file, attachment.filename, "application/octet-stream", as_attachment=True)

        asset = MediaAsset.objects.filter(file=path).filter(
            Q(user=request.user)
            | Q(reminders__user=F("user"), reminders__shares__shared_with=request.user)
        ).first()
        if not asset:
            raise Http404

        audio_type = AUDIO_TYPES.get(PurePosixPath(filename).suffix.lower())
        return self.open_file(asset.file, filename, audio_type or "application/octet-stream", not audio_type)

    @staticmethod
    def open_file(file, filename, content_type, as_attachment):
        try:
            stream = file.open("rb")
        except FileNotFoundError as exc:
            raise Http404 from exc
        response = FileResponse(stream, filename=filename, content_type=content_type, as_attachment=as_attachment)
        response["Cache-Control"] = "private, no-store"
        return response
