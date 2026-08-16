import io
import logging
import math
import struct
import wave

logger = logging.getLogger("voice_services")

# Conditional imports for free Google speech APIs
try:
    from gtts import gTTS
except ImportError:
    gTTS = None
    logger.warning("gTTS library is not installed. Falling back to MockTTSProvider.")

try:
    import speech_recognition as sr
except ImportError:
    sr = None
    logger.warning("speech_recognition library is not installed. Falling back to MockSTTProvider.")


class TTSProviderBase:
    def synthesize(self, text: str) -> bytes:
        raise NotImplementedError


class STTProviderBase:
    def transcribe(self, audio_bytes: bytes) -> str:
        raise NotImplementedError


class GTTSTTSProvider(TTSProviderBase):
    """
    100% Free Text-to-Speech using Google Translate's TTS engine (gTTS).
    No API keys, registration, or cost required. Supports Uzbek.
    """

    def synthesize(self, text: str) -> bytes:
        if not gTTS:
            logger.error("gTTS is not installed. Cannot synthesize.")
            raise RuntimeError("gTTS library is missing.")

        try:
            fp = io.BytesIO()
            # Generate speech audio. 'uz' language is fully supported by Google Translate TTS.
            tts = gTTS(text=text, lang="uz")
            tts.write_to_fp(fp)
            return fp.getvalue()
        except Exception as e:
            logger.error(f"Error in GTTSTTSProvider: {e}")
            raise e


class GoogleWebSTTProvider(STTProviderBase):
    """
    100% Free Speech-to-Text using Google Web Speech Recognition API.
    Used by Chrome for voice search. No API keys/payment required. Supports Uzbek.
    """

    def transcribe(self, audio_bytes: bytes) -> str:
        if not sr:
            logger.error("speech_recognition is not installed. Cannot transcribe.")
            return "Kutubxona o'rnatilmagan (speech_recognition)."

        try:
            # Read digital WAV media bytes in memory
            r = sr.Recognizer()
            with sr.AudioFile(io.BytesIO(audio_bytes)) as source:
                audio = r.record(source)

            # Request transcription from web engine (uz-UZ locale)
            text = r.recognize_google(audio, language="uz-UZ")
            return text
        except sr.UnknownValueError:
            logger.warning("Google Web Speech could not understand audio.")
            return "Ovozni aniqlab bo'lmadi."
        except sr.RequestError as e:
            logger.error(f"Google Web Speech request error: {e}")
            return f"Tizim xatoligi (API): {e}"
        except Exception as e:
            logger.error(f"Error in GoogleWebSTTProvider: {e}")
            return f"Transkriptsiyada xatolik: {e}"


class MockTTSProvider(TTSProviderBase):
    def synthesize(self, text: str) -> bytes:
        # Generates a brief 440Hz sine wave WAV file of 1 second
        sample_rate = 8000
        duration = 1.0
        num_samples = int(sample_rate * duration)

        buf = io.BytesIO()
        with wave.open(buf, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)  # 16-bit PCM
            wav.setframerate(sample_rate)

            frequency = 440.0
            for i in range(num_samples):
                # Calculate sine wave amplitude value
                value = int(16384.0 * math.sin(2.0 * math.pi * frequency * i / sample_rate))
                wav.writeframesraw(struct.pack("<h", value))

        return buf.getvalue()


class MockSTTProvider(STTProviderBase):
    def transcribe(self, audio_bytes: bytes) -> str:
        # Simple analysis simulation. In mock mode, we transcribe to a standard reminder target
        # so that testing flow will evaluate correctly
        return "Ertaga soat 10 da dori ichishni eslat"


def get_tts_provider() -> TTSProviderBase:
    if gTTS is not None:
        return GTTSTTSProvider()
    return MockTTSProvider()


def get_stt_provider() -> STTProviderBase:
    if sr is not None:
        return GoogleWebSTTProvider()
    return MockSTTProvider()
