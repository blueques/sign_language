"""
Text-to-Speech service — converts text to audio files
using gTTS (online) or pyttsx3 (offline).
"""

import os
import time
import uuid
import wave
from typing import Optional, Dict, Any
from loguru import logger

from app.config import settings


class TextToSpeechService:
    """Multi-backend TTS service."""

    def __init__(self):
        self._gtts_available = False
        self._pyttsx3_available = False
        self._init_backends()

    def _init_backends(self):
        try:
            import gtts
            self._gtts_available = True
            logger.info("gTTS available")
        except ImportError:
            logger.warning("gTTS not installed")

        try:
            import pyttsx3
            self._pyttsx3_available = True
            logger.info("pyttsx3 available")
        except (ImportError, Exception) as e:
            logger.warning(f"pyttsx3 not available: {e}")

    def _generate_output_path(self, ext: str = "mp3") -> str:
        """Generate unique output file path."""
        filename = f"tts_{int(time.time())}_{uuid.uuid4().hex[:8]}.{ext}"
        output_path = os.path.join(settings.UPLOAD_DIR, "audio", filename)
        return output_path

    def synthesize_gtts(
        self,
        text: str,
        language: str = "en",
        slow: bool = False,
    ) -> Dict[str, Any]:
        """Synthesize speech using Google TTS (online)."""
        from gtts import gTTS

        output_path = self._generate_output_path("mp3")

        tts = gTTS(text=text, lang=language, slow=slow)
        tts.save(output_path)

        # Get duration estimate (chars / ~15 chars per second)
        duration = len(text) / 15.0

        relative_url = f"/uploads/audio/{os.path.basename(output_path)}"

        return {
            "audio_path": output_path,
            "audio_url": relative_url,
            "duration_seconds": round(duration, 2),
            "engine": "gtts",
            "format": "mp3",
        }

    def synthesize_pyttsx3(
        self,
        text: str,
        rate: int = 150,
        voice_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Synthesize speech using pyttsx3 (offline)."""
        import pyttsx3

        output_path = self._generate_output_path("wav")

        engine = pyttsx3.init()
        engine.setProperty("rate", rate)

        if voice_id:
            engine.setProperty("voice", voice_id)
        else:
            voices = engine.getProperty("voices")
            if voices:
                engine.setProperty("voice", voices[0].id)

        engine.save_to_file(text, output_path)
        engine.runAndWait()
        engine.stop()

        # Get actual duration from WAV
        duration = 0.0
        try:
            with wave.open(output_path, "rb") as wf:
                frames = wf.getnframes()
                rate_val = wf.getframerate()
                duration = frames / float(rate_val) if rate_val > 0 else 0
        except Exception:
            duration = len(text) / 15.0

        relative_url = f"/uploads/audio/{os.path.basename(output_path)}"

        return {
            "audio_path": output_path,
            "audio_url": relative_url,
            "duration_seconds": round(duration, 2),
            "engine": "pyttsx3",
            "format": "wav",
        }

    def synthesize(
        self,
        text: str,
        language: str = "en",
        speed: float = 1.0,
        voice: str = "default",
        engine: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Convert text to speech audio file.

        Args:
            text: Text to synthesize.
            language: Language code (e.g., "en", "sw").
            speed: Speech speed multiplier.
            voice: Voice selection ("default", "male", "female").
            engine: Force engine ("gtts", "pyttsx3"). None=auto.

        Returns:
            Dict with audio_url, duration, engine, processing_time_ms.
        """
        start = time.perf_counter()

        if not text.strip():
            raise ValueError("Text cannot be empty")

        result = None

        slow = speed < 0.8

        if engine == "gtts" and self._gtts_available:
            result = self.synthesize_gtts(text, language, slow)
        elif engine == "pyttsx3" and self._pyttsx3_available:
            rate = int(150 * speed)
            result = self.synthesize_pyttsx3(text, rate)
        elif engine is not None:
            raise ValueError(f"Engine '{engine}' not available")

        # Auto-select
        if result is None:
            if self._gtts_available:
                try:
                    result = self.synthesize_gtts(text, language, slow)
                except Exception as e:
                    logger.warning(f"gTTS failed: {e}")

            if result is None and self._pyttsx3_available:
                try:
                    rate = int(150 * speed)
                    result = self.synthesize_pyttsx3(text, rate)
                except Exception as e:
                    logger.error(f"pyttsx3 also failed: {e}")

        if result is None:
            raise RuntimeError("No TTS engine available or all failed")

        elapsed = (time.perf_counter() - start) * 1000
        result["processing_time_ms"] = round(elapsed, 2)
        result["text"] = text

        logger.info(
            f"TTS [{result['engine']}]: '{text[:60]}...' "
            f"duration={result['duration_seconds']}s time={elapsed:.0f}ms"
        )
        return result

    @property
    def available_engines(self):
        engines = []
        if self._gtts_available:
            engines.append("gtts")
        if self._pyttsx3_available:
            engines.append("pyttsx3")
        return engines


# Module-level singleton
tts_service = TextToSpeechService()
