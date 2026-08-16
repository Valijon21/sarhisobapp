from django.http import HttpResponse
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from voice_services.providers import get_stt_provider, get_tts_provider


class TTSSynthesizeView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        text = request.data.get("text", "").strip()
        if not text:
            return Response({"error": "Matn kiritilmadi."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            provider = get_tts_provider()
            audio_bytes = provider.synthesize(text)

            response = HttpResponse(audio_bytes, content_type="audio/wav")
            response["Content-Disposition"] = 'attachment; filename="synthesis.wav"'
            return response
        except Exception as e:
            return Response(
                {"error": f"Audio sintez qilishda xatolik: {e}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class STTTranscribeView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        audio_file = request.FILES.get("file")
        if not audio_file:
            return Response({"error": "Audio fayl yuklanmadi."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            audio_bytes = audio_file.read()
            provider = get_stt_provider()
            transcription = provider.transcribe(audio_bytes)

            return Response({"text": transcription})
        except Exception as e:
            return Response({"error": f"Ovozni aniqlashda xatolik: {e}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
