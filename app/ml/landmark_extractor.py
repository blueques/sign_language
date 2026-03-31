"""
MediaPipe-based landmark extraction from images and video frames.
Extracts hand, pose, and (optionally) face landmarks for ML input.
"""

import os
import cv2
import numpy as np
from typing import Optional, Tuple, List, Dict
from loguru import logger

# ── Lazy-load MediaPipe ──────────────────────────────────────
_mp = None
_mp_holistic = None
_mp_hands = None
_mp_drawing = None


def _load_mediapipe():
    global _mp, _mp_holistic, _mp_hands, _mp_drawing
    if _mp is None:
        import mediapipe as mp
        _mp = mp
        _mp_holistic = mp.solutions.holistic
        _mp_hands = mp.solutions.hands
        _mp_drawing = mp.solutions.drawing_utils
        logger.info("MediaPipe loaded")
    return _mp, _mp_holistic, _mp_hands, _mp_drawing


class LandmarkExtractor:
    """
    Extract body / hand landmarks from images or video frames
    using MediaPipe Holistic.
    """

    def __init__(
        self,
        static_image_mode: bool = False,
        min_detection_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
        include_face: bool = False,
    ):
        mp, mp_holistic, _, _ = _load_mediapipe()
        self.include_face = include_face
        self.holistic = mp_holistic.Holistic(
            static_image_mode=static_image_mode,
            model_complexity=1,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )
        logger.info(
            f"LandmarkExtractor initialized (face={include_face})"
        )

    def extract_from_frame(self, frame: np.ndarray) -> Optional[np.ndarray]:
        """
        Extract landmarks from a single BGR frame.
        Returns a 1-D numpy array of all landmarks, or None if no body detected.

        Without face: 258 features  (2×63 hands + 132 pose)
        With face:    1662 features (2×63 hands + 132 pose + 1404 face)
        """
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.holistic.process(rgb)

        landmarks = []

        # ── Left hand (63 values) ────────────────────────────
        if results.left_hand_landmarks:
            for lm in results.left_hand_landmarks.landmark:
                landmarks.extend([lm.x, lm.y, lm.z])
        else:
            landmarks.extend([0.0] * 63)

        # ── Right hand (63 values) ───────────────────────────
        if results.right_hand_landmarks:
            for lm in results.right_hand_landmarks.landmark:
                landmarks.extend([lm.x, lm.y, lm.z])
        else:
            landmarks.extend([0.0] * 63)

        # ── Pose (132 values) ────────────────────────────────
        if results.pose_landmarks:
            for lm in results.pose_landmarks.landmark:
                landmarks.extend([lm.x, lm.y, lm.z, lm.visibility])
        else:
            landmarks.extend([0.0] * 132)

        # ── Face (1404 values) — optional ────────────────────
        if self.include_face:
            if results.face_landmarks:
                for lm in results.face_landmarks.landmark:
                    landmarks.extend([lm.x, lm.y, lm.z])
            else:
                landmarks.extend([0.0] * 1404)

        # Check if any body part was actually detected
        has_data = (
            results.left_hand_landmarks is not None
            or results.right_hand_landmarks is not None
            or results.pose_landmarks is not None
        )

        if not has_data:
            return None

        return np.array(landmarks, dtype=np.float32)

    def extract_from_video(
        self,
        video_path: str,
        max_frames: int = 30,
        sample_rate: int = 1,
    ) -> Tuple[Optional[np.ndarray], Dict]:
        """
        Extract landmark sequences from a video file.

        Returns:
          - numpy array of shape (num_frames, num_features) or None
          - metadata dict with frame count, fps, etc.
        """
        if not os.path.exists(video_path):
            logger.error(f"Video not found: {video_path}")
            return None, {"error": "file_not_found"}

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            logger.error(f"Cannot open video: {video_path}")
            return None, {"error": "cannot_open"}

        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        metadata = {
            "fps": fps,
            "total_frames": total_frames,
            "width": width,
            "height": height,
            "duration_seconds": total_frames / fps if fps > 0 else 0,
        }

        sequences: List[np.ndarray] = []
        frame_idx = 0
        extracted = 0

        while cap.isOpened() and extracted < max_frames:
            ret, frame = cap.read()
            if not ret:
                break

            if frame_idx % sample_rate == 0:
                landmarks = self.extract_from_frame(frame)
                if landmarks is not None:
                    sequences.append(landmarks)
                    extracted += 1

            frame_idx += 1

        cap.release()
        metadata["frames_extracted"] = extracted

        if not sequences:
            logger.warning(f"No landmarks extracted from {video_path}")
            return None, metadata

        sequence_array = np.array(sequences, dtype=np.float32)

        # Pad or truncate to max_frames
        if len(sequences) < max_frames:
            pad_count = max_frames - len(sequences)
            padding = np.zeros(
                (pad_count, sequences[0].shape[0]), dtype=np.float32
            )
            sequence_array = np.vstack([sequence_array, padding])
        elif len(sequences) > max_frames:
            sequence_array = sequence_array[:max_frames]

        metadata["final_shape"] = sequence_array.shape
        logger.info(
            f"Extracted {extracted} frames from {video_path}, "
            f"shape={sequence_array.shape}"
        )
        return sequence_array, metadata

    def extract_hands_from_frame(self, frame: np.ndarray) -> Optional[np.ndarray]:
        """
        Extract only hand landmarks (126 features: 2 hands × 21 × 3).
        Useful for fingerspelling recognition.
        """
        full = self.extract_from_frame(frame)
        if full is None:
            return None
        return full[:126]  # first 126 = left hand + right hand

    def close(self):
        """Release MediaPipe resources."""
        if self.holistic:
            self.holistic.close()
            logger.info("LandmarkExtractor closed")

    def __del__(self):
        self.close()
