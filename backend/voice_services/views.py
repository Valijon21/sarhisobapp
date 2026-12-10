import logging

from django.http import HttpResponse
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from voice_services.providers import get_stt_provider, get_tts_provider

logger = logging.getLogger("voice_services")
MAX_AUDIO_BYTES = 10 * 1024 * 1024


class TTSSynthesizeView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        text = request.data.get("text", "").strip()
        if not text:
            return Response({"error": "Matn kiritilmadi."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            provider = get_tts_provider()
            try:
                audio_bytes = provider.synthesize(text)
            except Exception as e:
                logger.warning(f"Primary TTS provider failed: {e}. Falling back to MockTTSProvider.")
                from voice_services.providers import MockTTSProvider
                provider = MockTTSProvider()
                audio_bytes = provider.synthesize(text)

            response = HttpResponse(audio_bytes, content_type="audio/wav")
            response["Content-Disposition"] = 'attachment; filename="synthesis.wav"'
            return response
        except Exception:
            logger.exception("request_failed")
            return Response(
                {"error": "Audio sintez qilishda xatolik yuz berdi."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class STTTranscribeView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        audio_file = request.FILES.get("file")
        if not audio_file:
            return Response({"error": "Audio fayl yuklanmadi."}, status=status.HTTP_400_BAD_REQUEST)

        if audio_file.size == 0:
            return Response({"error": "Audio fayl bo'sh."}, status=status.HTTP_400_BAD_REQUEST)
        if audio_file.size > MAX_AUDIO_BYTES:
            return Response({"error": "Audio fayl hajmi 10 MB dan oshmasligi kerak."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            audio_bytes = audio_file.read()
            logger.info(f"STT: Received file='{audio_file.name}' size={audio_file.size} bytes type='{audio_file.content_type}'")
            provider = get_stt_provider()
            transcription = provider.transcribe(audio_bytes, filename=audio_file.name)

            return Response({"text": transcription})
        except Exception:
            logger.exception("request_failed")
            return Response({"error": "Ovozni aniqlashda xatolik yuz berdi."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
