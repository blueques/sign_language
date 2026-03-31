"""
Sign Language Video Recognition service — processes video of a user
performing signs and converts to text using CNN/LSTM models.
"""
import os
import time
from collections import Counter
import numpy as np
from typing import Optional, Dict, Any, List, Tuple
from loguru import logger

# Add project root to path
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.config import settings
from app.ml.sign_language_model import model_manager
from app.ml.landmark_extractor import LandmarkExtractor
from app.services.tts_service import tts_service

class SignToTextService:
    def __init__(self):
        self._extractor: Optional[LandmarkExtractor] = None
        self._initialized = False

    def _ensure_initialized(self):
        if not self._initialized:
            self._extractor = LandmarkExtractor(static_image_mode=False, include_face=False)
            self._initialized = True
            logger.info("SignToTextService initialized")
            
    def _recognize_static_sequence(self, landmarks: np.ndarray, language: str = "ASL") -> List[Dict[str, Any]]:
        """Use CNN frame-by-frame for static sign recognition."""
        cnn = model_manager.get_cnn(language)
        labels = model_manager.get_cnn_labels(language)
        results = []
        for i, frame_landmarks in enumerate(landmarks):
            if np.all(frame_landmarks == 0): continue
            class_idx, confidence = cnn.predict(landmarks=frame_landmarks)
            sign = labels[class_idx] if class_idx < len(labels) else f"unknown_{class_idx}"
            results.append({"frame": i, "sign": sign, "confidence": round(confidence, 4), "type": "static"})
        return results

    def _recognize_dynamic(self, landmarks: np.ndarray, language: str = "ASL") -> List[Dict[str, Any]]:
        """Use LSTM for dynamic sign recognition."""
        # This function remains useful for ASL or other dynamic models
        lstm = model_manager.get_lstm(language)
        labels = model_manager.get_lstm_labels(language)
        # Simple implementation: just predict on the whole sequence
        class_idx, confidence = lstm.predict(landmarks)
        sign = labels[class_idx] if class_idx < len(labels) else f"unknown_{class_idx}"
        return [{"segment": 0, "sign": sign, "confidence": round(confidence, 4), "type": "dynamic"}]

    def _post_process_static(self, detections: List[Dict[str, Any]]) -> str:
        """Post-process a sequence of static detections to find the most likely sign."""
        if not detections: return ""
        # Count votes for each detected sign
        sign_counts = Counter(d['sign'] for d in detections if d['confidence'] > 0.4)
        if not sign_counts: return ""
        # The final result is the sign that was detected most often
        most_common_sign = sign_counts.most_common(1)[0][0]
        return most_common_sign

    async def recognize(self, video_path: str, language: str = "ASL", generate_audio: bool = False) -> Dict[str, Any]:
        """Full pipeline: video -> landmarks -> ML prediction -> text (-> audio)."""
        start_time = time.perf_counter()
        self._ensure_initialized()
        
        # --- Landmark Extraction ---
        landmarks, metadata = self._extractor.extract_from_video(video_path, max_frames=60, sample_rate=2)
        if landmarks is None:
            return {"text": "", "error": "No body/hand landmarks detected."}

        # --- Model Prediction ---
        text = ""
        detections = []
        avg_confidence = 0.0

        if language.upper() == "KSL":
            # For KSL, we use our trained static CNN model on each frame
            logger.info("Using KSL static recognition (CNN) pipeline.")
            detections = self._recognize_static_sequence(landmarks, "KSL")
            text = self._post_process_static(detections)
            if detections:
                avg_confidence = np.mean([d['confidence'] for d in detections])
        else:
            # For ASL (or other future dynamic languages), use the LSTM
            logger.info("Using ASL dynamic recognition (LSTM) pipeline.")
            detections = self._recognize_dynamic(landmarks, "ASL")
            if detections:
                text = detections[0]['sign']
                avg_confidence = detections[0]['confidence']

        # --- Optional TTS ---
        audio_url = None
        if generate_audio and text:
            try:
                tts_result = tts_service.synthesize(text)
                audio_url = tts_result.get("audio_url")
            except Exception as e:
                logger.error(f"TTS generation failed: {e}")

        elapsed_ms = (time.perf_counter() - start_time) * 1000
        logger.info(f"Sign-to-Text [{language}]: '{text}' conf={avg_confidence:.2f} time={elapsed_ms:.0f}ms")

        return {
            "text": text,
            "signs_detected": detections,
            "confidence": float(avg_confidence),
            "language": language,
            "processing_time_ms": elapsed_ms,
            "audio_url": audio_url,
        }

sign_to_text_service = SignToTextService()

