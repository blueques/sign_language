"""
Text-to-Sign Language service — converts text into sign language
animation data (JSON frames for a 3D avatar or frontend renderer).

Supports ASL and KSL with word-level and phrase-level mappings,
fingerspelling fallback for unknown words, and NLP preprocessing.
"""

import os
import json
import time
from typing import List, Dict, Any, Optional, Tuple
from loguru import logger

from app.config import settings
from app.models.schemas import SignAnimationFrame, TextToSignResponse
from app.utils.helpers import normalize_text, text_to_words


class TextToSignService:
    """
    Converts text to sign language animation data.

    Pipeline:
      1. NLP preprocessing (tokenize, normalize, handle phrases)
      2. Phrase matching (multi-word signs)
      3. Word-level sign lookup
      4. Fingerspelling fallback for unknown words
      5. Generate animation frame sequence
    """

    def __init__(self):
        self._asl_mappings: Dict[str, Any] = {}
        self._ksl_mappings: Dict[str, Any] = {}
        self._nlp_loaded = False
        self._load_mappings()
        self._load_nlp()

    def _load_mappings(self):
        """Load sign language mappings from JSON files."""
        asl_path = os.path.join(settings.DATA_DIR, "sign_mappings", "asl_mappings.json")
        ksl_path = os.path.join(settings.DATA_DIR, "sign_mappings", "ksl_mappings.json")

        for path, attr in [(asl_path, "_asl_mappings"), (ksl_path, "_ksl_mappings")]:
            if os.path.exists(path):
                with open(path, "r") as f:
                    setattr(self, attr, json.load(f))
                lang = getattr(self, attr).get("_meta", {}).get("language", "?")
                word_count = len(getattr(self, attr).get("words", {}))
                logger.info(f"Loaded {lang} mappings: {word_count} words")
            else:
                logger.warning(f"Mapping file not found: {path}")

    def _load_nlp(self):
        """Load NLP tools for text preprocessing."""
        try:
            import nltk
            try:
                nltk.data.find("tokenizers/punkt_tab")
            except LookupError:
                nltk.download("punkt_tab", quiet=True)
            try:
                nltk.data.find("taggers/averaged_perceptron_tagger")
            except LookupError:
                nltk.download("averaged_perceptron_tagger", quiet=True)
            self._nlp_loaded = True
            logger.info("NLTK loaded for text preprocessing")
        except Exception as e:
            logger.warning(f"NLTK not available: {e}")
            self._nlp_loaded = False

    def _get_mappings(self, language: str) -> Dict[str, Any]:
        """Get mapping dict for specified language."""
        if language.upper() == "KSL":
            return self._ksl_mappings
        return self._asl_mappings

    def _preprocess_text(self, text: str) -> List[str]:
        """
        NLP preprocessing: tokenize and simplify grammar
        for sign language word order.

        Sign languages often drop articles, copulas, and use
        topic-comment structure.
        """
        # Normalize
        text = normalize_text(text)

        # Remove articles and copulas (sign languages typically omit these)
        skip_words = {
            "a", "an", "the", "is", "am", "are", "was", "were",
            "be", "been", "being", "do", "does", "did",
            "to", "of", "in", "on", "at", "for", "with",
        }

        words = text.split()
        filtered = [w for w in words if w not in skip_words]

        return filtered if filtered else words

    def _match_phrases(
        self, words: List[str], mappings: Dict[str, Any]
    ) -> List[str]:
        """
        Try to match multi-word phrases first, then fall back to
        individual words. Uses greedy longest-match.
        """
        phrases = mappings.get("common_phrases", {})
        word_map = mappings.get("words", {})

        result: List[str] = []
        i = 0

        while i < len(words):
            matched = False

            # Try longest phrase first (up to 5 words)
            for length in range(min(5, len(words) - i), 1, -1):
                phrase = " ".join(words[i:i + length])
                if phrase in phrases or phrase in word_map:
                    result.append(phrase)
                    i += length
                    matched = True
                    break

            if not matched:
                result.append(words[i])
                i += 1

        return result

    def _get_sign_data(
        self, word: str, mappings: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Look up sign data for a word or phrase."""
        words_map = mappings.get("words", {})
        phrases_map = mappings.get("common_phrases", {})

        # Direct word match
        if word in words_map:
            return words_map[word]

        # Phrase match (returns list of component signs)
        if word in phrases_map:
            return {"type": "phrase", "components": phrases_map[word]}

        return None

    def _fingerspell(
        self, word: str, mappings: Dict[str, Any]
    ) -> List[SignAnimationFrame]:
        """
        Generate fingerspelling animation frames for an unknown word.
        Each letter becomes one animation frame.
        """
        alphabet = mappings.get("alphabet", {})
        frames: List[SignAnimationFrame] = []

        for idx, char in enumerate(word):
            if char in alphabet:
                letter_data = alphabet[char]
                frames.append(SignAnimationFrame(
                    sign=f"fingerspell_{char.upper()}",
                    word=word,
                    frame_index=idx,
                    duration_ms=letter_data.get("duration_ms", 400),
                    hand_landmarks=letter_data.get("dominant_hand"),
                    facial_expression="neutral",
                    transition_type="quick",
                ))
            else:
                # Space or punctuation — short pause
                frames.append(SignAnimationFrame(
                    sign="pause",
                    word=word,
                    frame_index=idx,
                    duration_ms=200,
                    facial_expression="neutral",
                    transition_type="hold",
                ))

        return frames

    def _word_to_frames(
        self,
        token: str,
        frame_offset: int,
        mappings: Dict[str, Any],
        speed: float = 1.0,
    ) -> List[SignAnimationFrame]:
        """Convert a single word/phrase token to animation frames."""
        sign_data = self._get_sign_data(token, mappings)

        if sign_data is None:
            # Fingerspell unknown words
            return self._fingerspell(token, mappings)

        sign_type = sign_data.get("type", "single_sign")

        if sign_type == "phrase":
            # Expand phrase into component signs
            components = sign_data.get("components", [])
            frames: List[SignAnimationFrame] = []
            for comp in components:
                comp_frames = self._word_to_frames(
                    comp, frame_offset + len(frames), mappings, speed
                )
                frames.extend(comp_frames)
            return frames

        # Single sign
        duration = int(sign_data.get("duration_ms", 500) / speed)

        hand_data = {}
        if "dominant_hand" in sign_data:
            hand_data["dominant_hand"] = sign_data["dominant_hand"]
        if "both_hands" in sign_data:
            hand_data["both_hands"] = sign_data["both_hands"]

        body_data = {}
        if "movement" in sign_data:
            body_data["movement"] = sign_data["movement"]

        frame = SignAnimationFrame(
            sign=token.replace(" ", "_"),
            word=token,
            frame_index=frame_offset,
            duration_ms=duration,
            hand_landmarks=hand_data if hand_data else None,
            body_landmarks=body_data if body_data else None,
            facial_expression=sign_data.get("facial_expression", "neutral"),
            transition_type="smooth",
        )

        return [frame]

    def convert(
        self,
        text: str,
        language: str = "ASL",
        speed: float = 1.0,
    ) -> TextToSignResponse:
        """
        Convert text to sign language animation data.

        Args:
            text: Input text to convert.
            language: "ASL" or "KSL".
            speed: Animation speed multiplier.

        Returns:
            TextToSignResponse with animation frame data.
        """
        start = time.perf_counter()

        mappings = self._get_mappings(language)

        # NLP preprocessing
        words = self._preprocess_text(text)

        # Phrase matching
        tokens = self._match_phrases(words, mappings)

        # Generate frames
        all_frames: List[SignAnimationFrame] = []
        frame_offset = 0

        for token in tokens:
            frames = self._word_to_frames(token, frame_offset, mappings, speed)
            all_frames.extend(frames)
            frame_offset += len(frames)

            # Add transition pause between signs
            all_frames.append(SignAnimationFrame(
                sign="transition",
                word="",
                frame_index=frame_offset,
                duration_ms=int(150 / speed),
                facial_expression="neutral",
                transition_type="blend",
            ))
            frame_offset += 1

        # Remove trailing transition
        if all_frames and all_frames[-1].sign == "transition":
            all_frames.pop()

        total_duration = sum(f.duration_ms for f in all_frames)
        elapsed = (time.perf_counter() - start) * 1000

        logger.info(
            f"Text-to-Sign [{language}]: '{text[:60]}' → "
            f"{len(all_frames)} frames, {total_duration}ms duration, "
            f"processing={elapsed:.0f}ms"
        )

        return TextToSignResponse(
            original_text=text,
            language=language,
            signs=all_frames,
            total_duration_ms=total_duration,
            animation_url=None,
            processing_time_ms=round(elapsed, 2),
        )

    @property
    def supported_words(self) -> Dict[str, List[str]]:
        """Return list of supported words per language."""
        return {
            "ASL": list(self._asl_mappings.get("words", {}).keys()),
            "KSL": list(self._ksl_mappings.get("words", {}).keys()),
        }


# Module-level singleton
text_to_sign_service = TextToSignService()
