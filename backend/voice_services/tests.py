import io
import os
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from voice_services import providers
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


class GeminiSTTTests(TestCase):
    def provider(self):
        return providers.GeminiSTTProvider()

    def run_stt(self, audio=b"audio", filename="speech.webm", reply="  salom  "):
        response = Mock(status_code=200, raise_for_status=lambda: None,
                        json=lambda: {"candidates": [{"content": {"parts": [{"text": reply}]}}]})
        with override_settings(GEMINI_API_KEY="k", GEMINI_STT_MODEL="stt-model"), \
                patch("ai_assistant.providers.requests.post", return_value=response) as post:
            text = self.provider().transcribe(audio, filename=filename)
        return text, post

    def test_sends_audio_inline_with_the_right_mime_type_and_model(self):
        text, post = self.run_stt(b"abc", "user_speech.webm")
        body = post.call_args.kwargs["json"]
        self.assertEqual(text, "salom")
        self.assertIn("stt-model", post.call_args.args[0])
        inline = body["contents"][0]["parts"][1]["inlineData"]
        self.assertEqual(inline, {"mimeType": "audio/webm", "data": "YWJj"})
        self.assertNotIn("generationConfig", body)  # plain text answer, not JSON mode
        self.assertGreaterEqual(post.call_args.kwargs["timeout"], 30)

    def test_unsupported_format_and_oversized_audio_are_rejected_before_any_request(self):
        for audio, name in ((b"x", "voice.caf"), (b"x" * (providers.GeminiSTTProvider.MAX_BYTES + 1), "big.wav")):
            with patch("ai_assistant.providers.requests.post") as post, override_settings(GEMINI_API_KEY="k"):
                with self.assertRaises(ValueError):
                    self.provider().transcribe(audio, filename=name)
            post.assert_not_called()

    def test_provider_choice(self):
        cases = [
            ({"AI_PROVIDER": "gemini", "GEMINI_API_KEY": "g", "OPENAI_API_KEY": "o"}, "GeminiSTTProvider"),
            ({"AI_PROVIDER": "", "GEMINI_API_KEY": "g", "OPENAI_API_KEY": "o"}, "OpenAIWhisperSTTProvider"),
            ({"AI_PROVIDER": "", "GEMINI_API_KEY": "g", "OPENAI_API_KEY": None}, "GeminiSTTProvider"),
            ({"AI_PROVIDER": "deepseek", "GEMINI_API_KEY": "g", "OPENAI_API_KEY": None}, None),
        ]
        for conf, expected in cases:
            with override_settings(**conf):
                name = type(providers.get_stt_provider()).__name__
            if expected:
                self.assertEqual(name, expected)
            else:
                self.assertNotEqual(name, "GeminiSTTProvider")


class STTUploadValidationTests(APITestCase):
    def setUp(self):
        self.client.force_authenticate(user=User.objects.create_user(username="stt", email="stt@example.com", password="pw12345678"))  # nosec

    def post(self, content):
        upload = io.BytesIO(content)
        upload.name = "s.webm"
        with patch("voice_services.views.get_stt_provider") as provider:
            res = self.client.post("/api/v1/voice/transcribe/", {"file": upload}, format="multipart")
        return res, provider

    def test_empty_and_oversized_uploads_get_400_without_calling_the_provider(self):
        for content in (b"", b"x" * (10 * 1024 * 1024 + 1)):
            res, provider = self.post(content)
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
            provider.assert_not_called()
