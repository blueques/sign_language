"""
Speech-to-Text service — converts audio files to text using
multiple backends (Google, Vosk offline, Sphinx).
"""

import os
import time
import json
import wave
import subprocess
from typing import Optional, Dict, Any, List, Tuple
from loguru import logger

from app.config import settings


class SpeechToTextService:
    """
    Multi-backend speech recognition service.

    Priority:
      1. Vosk (offline, fast, good accuracy)
      2. Google Web Speech API (online, free tier)
      3. Fallback to error
    """

    def __init__(self):
        self._vosk_model = None
        self._vosk_available = False
        self._sr_available = False
        self._init_backends()

    def _init_backends(self):
        """Try to load available speech recognition backends."""

        # ── Try Vosk ─────────────────────────────────────────
        try:
            from vosk import Model as VoskModel, KaldiRecognizer
            model_path = settings.VOSK_MODEL_PATH
            if os.path.exists(model_path):
                self._vosk_model = VoskModel(model_path)
                self._vosk_available = True
                logger.info(f"Vosk model loaded from {model_path}")
            else:
                logger.warning(
                    f"Vosk model not found at {model_path}. "
                    "Download from https://alphacephei.com/vosk/models"
                )
        except ImportError:
            logger.warning("Vosk not installed, skipping offline STT")

        # ── Try SpeechRecognition ────────────────────────────
        try:
            import speech_recognition
            self._sr_available = True
            logger.info("SpeechRecognition library available")
        except ImportError:
            logger.warning("SpeechRecognition not installed")

    def _convert_to_wav(self, input_path: str) -> str:
        """Convert any audio format to 16kHz mono WAV using ffmpeg."""
        wav_path = input_path.rsplit(".", 1)[0] + "_converted.wav"
        if input_path.lower().endswith(".wav"):
            # Check if already correct format
            try:
                with wave.open(input_path, "rb") as wf:
                    if wf.getnchannels() == 1 and wf.getframerate() == 16000:
                        return input_path
            except Exception:
                pass

        try:
            subprocess.run(
                [
                    "ffmpeg", "-y", "-i", input_path,
                    "-ar", "16000", "-ac", "1", "-f", "wav", wav_path,
                ],
                capture_output=True,
                check=True,
                timeout=30,
            )
            logger.debug(f"Converted {input_path} → {wav_path}")
            return wav_path
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            logger.warning(f"ffmpeg conversion failed: {e}, using original")
            return input_path

    def transcribe_vosk(self, audio_path: str) -> Dict[str, Any]:
        """Transcribe using Vosk (offline)."""
        from vosk import KaldiRecognizer

        wav_path = self._convert_to_wav(audio_path)

        with wave.open(wav_path, "rb") as wf:
            recognizer = KaldiRecognizer(self._vosk_model, wf.getframerate())
            recognizer.SetWords(True)

            results = []
            while True:
                data = wf.readframes(4000)
                if len(data) == 0:
                    break
                if recognizer.AcceptWaveform(data):
                    part = json.loads(recognizer.Result())
                    results.append(part)

            final = json.loads(recognizer.FinalResult())
            results.append(final)

        # Combine all partial results
        full_text = " ".join(
            r.get("text", "") for r in results
        ).strip()

        # Extract word-level data
        words = []
        for r in results:
            if "result" in r:
                for w in r["result"]:
                    words.append({
                        "word": w.get("word", ""),
                        "start": w.get("start", 0),
                        "end": w.get("end", 0),
                        "confidence": w.get("conf", 0),
                    })

        # Clean up converted file
        if wav_path != audio_path and os.path.exists(wav_path):
            os.remove(wav_path)

        avg_conf = (
            sum(w["confidence"] for w in words) / len(words)
            if words else 0.0
        )

        return {
            "text": full_text,
            "confidence": avg_conf,
            "words": words,
            "engine": "vosk",
        }

    def transcribe_google(self, audio_path: str) -> Dict[str, Any]:
        """Transcribe using Google Web Speech API (online)."""
        import speech_recognition as sr

        recognizer = sr.Recognizer()
        recognizer.energy_threshold = 300
        recognizer.dynamic_energy_threshold = True

        wav_path = self._convert_to_wav(audio_path)

        with sr.AudioFile(wav_path) as source:
            audio_data = recognizer.record(source)

        try:
            # Get full result with confidence
            result = recognizer.recognize_google(
                audio_data, show_all=True, language="en-US"
            )

            if not result or not result.get("alternative"):
                return {
                    "text": "",
                    "confidence": 0.0,
                    "words": [],
                    "engine": "google",
                }

            best = result["alternative"][0]
            text = best.get("transcript", "")
            confidence = best.get("confidence", 0.8)

            return {
                "text": text,
                "confidence": float(confidence),
                "words": [],
                "engine": "google",
            }

        except Exception as e:
            logger.error(f"Google STT error: {e}")
            raise

        finally:
            if wav_path != audio_path and os.path.exists(wav_path):
                os.remove(wav_path)

    def transcribe(
        self,
        audio_path: str,
        engine: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Transcribe audio file to text.

        Args:
            audio_path: Path to the audio file.
            engine: Force a specific engine ("vosk", "google").
                    None = auto-select best available.

        Returns:
            Dict with keys: text, confidence, words, engine
        """
        start = time.perf_counter()

        if not os.path.exists(audio_path):
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        result = None

        # ── Specific engine requested ────────────────────────
        if engine == "vosk" and self._vosk_available:
            result = self.transcribe_vosk(audio_path)
        elif engine == "google" and self._sr_available:
            result = self.transcribe_google(audio_path)
        elif engine is not None:
            raise ValueError(f"Engine '{engine}' not available")

        # ── Auto-select ──────────────────────────────────────
        if result is None:
            if self._vosk_available:
                try:
                    result = self.transcribe_vosk(audio_path)
                except Exception as e:
                    logger.warning(f"Vosk failed, trying Google: {e}")

            if result is None and self._sr_available:
                try:
                    result = self.transcribe_google(audio_path)
                except Exception as e:
                    logger.error(f"Google STT also failed: {e}")

        if result is None:
            result = {
                "text": "",
                "confidence": 0.0,
                "words": [],
                "engine": "none",
                "error": "No STT engine available or all failed",
            }

        elapsed = (time.perf_counter() - start) * 1000
        result["processing_time_ms"] = round(elapsed, 2)
        logger.info(
            f"STT [{result['engine']}]: '{result['text'][:80]}...' "
            f"conf={result['confidence']:.2f} time={elapsed:.0f}ms"
        )
        return result

    @property
    def available_engines(self) -> List[str]:
        engines = []
        if self._vosk_available:
            engines.append("vosk")
        if self._sr_available:
            engines.append("google")
        return engines


# Module-level singleton
speech_service = SpeechToTextService()
