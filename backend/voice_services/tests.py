import io
import os
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase

from voice_services.providers import MockSTTProvider, MockTTSProvider

User = get_user_model()


class VoiceServicesAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="voiceuser", email="voice@example.com", password="password123")  # nosec

    @patch("voice_services.views.get_tts_provider", return_value=MockTTSProvider())
    def test_tts_synthesize_produces_wav_audio_flow(self, mock_provider):
        self.client.force_authenticate(user=self.user)
        res = self.client.post("/api/v1/voice/synthesize/", {"text": "Dori ichish vaqti bo'ldi"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res["Content-Type"], "audio/wav")

        # Verify WAV bytes starts with standard 'RIFF' and contain 'WAVE' header signatures
        audio_content = res.content
        self.assertTrue(audio_content.startswith(b"RIFF"))
        self.assertIn(b"WAVE", audio_content[:16])

    def test_tts_synthesize_bad_request_on_empty_text(self):
        self.client.force_authenticate(user=self.user)
        res = self.client.post("/api/v1/voice/synthesize/", {"text": ""}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    @patch("voice_services.views.get_stt_provider", return_value=MockSTTProvider())
    def test_stt_transcribing_parses_audio_input(self, mock_provider):
        self.client.force_authenticate(user=self.user)
        # Create a mock file
        mock_file = io.BytesIO(b"RIFFFakeWavDataFormatHeaderFieldBytes")
        mock_file.name = "recording.wav"

        res = self.client.post("/api/v1/voice/transcribe/", {"file": mock_file}, format="multipart")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        # Verify mock speech recognition translated output phrase
        self.assertEqual(res.data["text"], "Ertaga soat 10 da dori ichishni eslat")

    def test_voice_endpoints_require_authentication(self):
        res = self.client.post("/api/v1/voice/synthesize/", {"text": "Test"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

        res = self.client.post("/api/v1/voice/transcribe/", {"file": io.BytesIO(b"123")}, format="multipart")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class LocalWhisperTempFileTests(TestCase):
    def test_each_request_uses_its_own_temp_file(self):
        from voice_services import providers

        paths = []

        def fake_transcribe(path, **kwargs):
            paths.append(path)
            with open(path, "rb") as f:
                return {"text": f.read().decode()}

        model = Mock()
        model.transcribe.side_effect = fake_transcribe
        with patch.object(providers, "whisper", Mock()), \
                patch.object(providers.LocalWhisperSTTProvider, "get_model", return_value=model):
            stt = providers.LocalWhisperSTTProvider()
            self.assertEqual(stt.transcribe(b"first user", filename="a.webm"), "first user")
            self.assertEqual(stt.transcribe(b"second user", filename="b.webm"), "second user")

        self.assertNotEqual(paths[0], paths[1])
        self.assertFalse(any(os.path.exists(p) for p in paths))
