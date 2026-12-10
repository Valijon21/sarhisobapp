import io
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
    def test_tts_synthesize_produces_wav_audio_flow(self, _mock_provider):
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
    def test_stt_transcribing_parses_audio_input(self, _mock_provider):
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


class GeminiSTTTests(TestCase):
    def provider(self):
        return providers.GeminiSTTProvider()

    def run_stt(self, audio=b"audio", filename="speech.webm", reply="  salom  "):
        response = Mock(
            status_code=200,
            raise_for_status=lambda: None,
            json=lambda: {"candidates": [{"content": {"parts": [{"text": reply}]}}]},
        )
        with (
            override_settings(GEMINI_API_KEY="k", GEMINI_STT_MODEL="stt-model"),
            patch("ai_assistant.providers.requests.post", return_value=response) as post,
        ):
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
            with (
                patch("ai_assistant.providers.requests.post") as post,
                override_settings(GEMINI_API_KEY="k"),
                self.assertRaises(ValueError),
            ):
                self.provider().transcribe(audio, filename=name)
            post.assert_not_called()

    def test_provider_choice(self):
        cases = [
            ({"GEMINI_API_KEY": "g"}, "GeminiSTTProvider"),
            ({"GEMINI_API_KEY": None}, "MockSTTProvider"),
        ]
        for conf, expected in cases:
            with override_settings(**conf):
                self.assertEqual(type(providers.get_stt_provider()).__name__, expected)


class STTUploadValidationTests(APITestCase):
    def setUp(self):
        self.client.force_authenticate(
            user=User.objects.create_user(username="stt", email="stt@example.com", password="pw12345678")
        )  # nosec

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


class GeminiTTSTests(TestCase):
    def synth(self, text="Eslatma: dori ichish", **conf):
        import wave as wavemod

        pcm = b"\x01\x00" * 2400
        provider = Mock()
        provider.generate_speech.return_value = pcm
        with (
            override_settings(GEMINI_API_KEY="k", GEMINI_TTS_VOICE="Puck", GEMINI_TTS_MODEL="tts-model", **conf),
            patch("ai_assistant.providers.GeminiProvider", return_value=provider) as cls,
        ):
            wav = providers.GeminiTTSProvider().synthesize(text)
        with wavemod.open(io.BytesIO(wav)) as w:
            params = (w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes())
        return params, provider, cls

    def test_wraps_pcm_in_a_playable_wav_with_the_configured_voice_and_model(self):
        from django.core.cache import cache

        cache.clear()
        params, provider, cls = self.synth()
        self.assertEqual(params, (1, 2, 24000, 2400))
        provider.generate_speech.assert_called_once_with("Eslatma: dori ichish", "Puck")
        self.assertEqual(cls.call_args.kwargs["model"], "tts-model")

    def test_same_text_is_synthesized_once(self):
        from django.core.cache import cache

        cache.clear()
        self.synth("bir xil matn")
        _, provider, _ = self.synth("bir xil matn")
        provider.generate_speech.assert_not_called()

    def test_gemini_is_chosen_when_a_key_is_set(self):
        with override_settings(GEMINI_API_KEY="g"):
            self.assertEqual(type(providers.get_tts_provider()).__name__, "GeminiTTSProvider")


class TTSViewTests(APITestCase):
    def setUp(self):
        self.client.force_authenticate(
            user=User.objects.create_user(username="tts", email="tts@example.com", password="pw12345678")
        )  # nosec

    def test_provider_failure_is_reported_not_replaced_by_a_beep(self):
        failing = Mock()
        failing.synthesize.side_effect = RuntimeError("down")
        with patch("voice_services.views.get_tts_provider", return_value=failing):
            res = self.client.post("/api/v1/voice/synthesize/", {"text": "salom"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_502_BAD_GATEWAY)

    def test_overlong_text_is_rejected(self):
        with patch("voice_services.views.get_tts_provider") as provider:
            res = self.client.post("/api/v1/voice/synthesize/", {"text": "x" * 501}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        provider.assert_not_called()


class SilentRecordingTests(APITestCase):
    def test_empty_transcript_is_reported_as_unheard(self):
        self.client.force_authenticate(
            user=User.objects.create_user(username="quiet", email="q@example.com", password="pw12345678")
        )  # nosec
        upload = io.BytesIO(b"silence")
        upload.name = "s.webm"
        silent = Mock()
        silent.transcribe.return_value = "   "
        with patch("voice_services.views.get_stt_provider", return_value=silent):
            res = self.client.post("/api/v1/voice/transcribe/", {"file": upload}, format="multipart")
        self.assertEqual(res.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)
        self.assertIn("Ovoz eshitilmadi", res.data["error"])


class RateLimitTests(APITestCase):
    def setUp(self):
        self.client.force_authenticate(
            user=User.objects.create_user(username="rl", email="rl@example.com", password="pw12345678")
        )  # nosec

    def quota_error(self):
        import requests

        return requests.HTTPError(response=Mock(status_code=429))

    def test_tts_quota_is_reported_as_429_with_a_clear_message(self):
        provider = Mock()
        provider.synthesize.side_effect = self.quota_error()
        with patch("voice_services.views.get_tts_provider", return_value=provider):
            res = self.client.post("/api/v1/voice/synthesize/", {"text": "salom"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertIn("limiti", res.data["error"])

    def test_stt_quota_is_reported_as_429(self):
        provider = Mock()
        provider.transcribe.side_effect = self.quota_error()
        upload = io.BytesIO(b"audio")
        upload.name = "s.webm"
        with patch("voice_services.views.get_stt_provider", return_value=provider):
            res = self.client.post("/api/v1/voice/transcribe/", {"file": upload}, format="multipart")
        self.assertEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
