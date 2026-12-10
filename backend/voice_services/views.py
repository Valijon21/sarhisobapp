import logging

from django.http import HttpResponse
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from voice_services.providers import get_stt_provider, get_tts_provider

logger = logging.getLogger("voice_services")
MAX_AUDIO_BYTES = 10 * 1024 * 1024
MAX_TTS_CHARS = 500
RATE_LIMITED = "Ovozli xizmat limiti vaqtincha tugadi. Bir daqiqadan keyin urinib ko'ring."


def is_rate_limited(exc):
    """True when the upstream AI API answered 429 (quota), so the client can say so instead of 'error'."""
    return getattr(getattr(exc, "response", None), "status_code", None) == 429


class TTSSynthesizeView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        text = request.data.get("text", "").strip()
        if not text:
            return Response({"error": "Matn kiritilmadi."}, status=status.HTTP_400_BAD_REQUEST)

        if len(text) > MAX_TTS_CHARS:
            return Response(
                {"error": f"Matn {MAX_TTS_CHARS} belgidan oshmasligi kerak."}, status=status.HTTP_400_BAD_REQUEST
            )

        try:
            audio_bytes = get_tts_provider().synthesize(text)
        except Exception as exc:
            if is_rate_limited(exc):
                logger.warning("tts_rate_limited")
                return Response({"error": RATE_LIMITED}, status=status.HTTP_429_TOO_MANY_REQUESTS)
            # A beep standing in for speech looked like success; report the failure instead.
            logger.exception("tts_failed")
            return Response({"error": "Audio sintez qilishda xatolik yuz berdi."}, status=status.HTTP_502_BAD_GATEWAY)

        response = HttpResponse(audio_bytes, content_type="audio/wav")
        response["Content-Disposition"] = 'attachment; filename="synthesis.wav"'
        return response


class STTTranscribeView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):  # noqa: PLR0911 - one early answer per kind of bad upload
        audio_file = request.FILES.get("file")
        if not audio_file:
            return Response({"error": "Audio fayl yuklanmadi."}, status=status.HTTP_400_BAD_REQUEST)

        if audio_file.size == 0:
            return Response({"error": "Audio fayl bo'sh."}, status=status.HTTP_400_BAD_REQUEST)
        if audio_file.size > MAX_AUDIO_BYTES:
            return Response(
                {"error": "Audio fayl hajmi 10 MB dan oshmasligi kerak."}, status=status.HTTP_400_BAD_REQUEST
            )

        try:
            audio_bytes = audio_file.read()
            logger.info(
                f"STT: Received file='{audio_file.name}' size={audio_file.size} bytes type='{audio_file.content_type}'"
            )
            provider = get_stt_provider()
            transcription = (provider.transcribe(audio_bytes, filename=audio_file.name) or "").strip()

            if not transcription:
                # A silent recording (wrong or muted microphone) must not look like a successful empty note.
                return Response(
                    {"error": "Ovoz eshitilmadi. Mikrofonni tekshiring yoki boshqasini tanlang."},
                    status=status.HTTP_422_UNPROCESSABLE_ENTITY,
                )
            return Response({"text": transcription})
        except Exception as exc:
            if is_rate_limited(exc):
                logger.warning("stt_rate_limited")
                return Response({"error": RATE_LIMITED}, status=status.HTTP_429_TOO_MANY_REQUESTS)
            logger.exception("request_failed")
            return Response(
                {"error": "Ovozni aniqlashda xatolik yuz berdi."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
