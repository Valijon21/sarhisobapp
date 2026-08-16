from django.urls import path

from voice_services.views import STTTranscribeView, TTSSynthesizeView

urlpatterns = [
    path("synthesize/", TTSSynthesizeView.as_view(), name="tts_synthesize"),
    path("transcribe/", STTTranscribeView.as_view(), name="stt_transcribe"),
]
