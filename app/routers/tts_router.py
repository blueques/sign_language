"""
Text-to-Speech endpoint — accepts text and returns audio file URL.

Endpoint:
  POST /api/text-to-speech  — Text → Audio URL
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from loguru import logger

from app.database import get_db
from app.models.schemas import (
    TextToSpeechRequest, TextToSpeechResponse, ErrorResponse,
)
from app.models.user import User
from app.services.tts_service import tts_service
from app.services.translation_log_service import translation_log_service
from app.middleware.auth_middleware import get_current_user_optional

router = APIRouter(prefix="/api", tags=["Text-to-Speech"])


@router.post(
    "/text-to-speech",
    response_model=TextToSpeechResponse,
    summary="Convert text to speech audio",
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
async def text_to_speech(
    request: TextToSpeechRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    """
    Convert text to speech and return an audio file URL.

    **Engines:**
    - `gTTS` — Google Text-to-Speech (online, high quality, MP3)
    - `pyttsx3` — Offline TTS (lower quality, WAV)

    **Parameters:**
    - **text**: Text to convert (1-5000 characters)
    - **language**: Language code (e.g., 'en' for English, 'sw' for Swahili)
    - **speed**: Speech speed multiplier (0.5 = slow, 2.0 = fast)
    - **voice**: Voice selection ('default', 'male', 'female')
    """
    if not request.text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Text cannot be empty",
        )

    # ── Synthesize ───────────────────────────────────────────
    try:
        result = tts_service.synthesize(
            text=request.text,
            language=request.language,
            speed=request.speed,
            voice=request.voice,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"TTS failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Text-to-speech conversion failed: {str(e)}",
        )

    # ── Log translation ──────────────────────────────────────
    user_id = current_user.id if current_user else None
    try:
        translation_log_service.log_translation(
            db=db,
            user_id=user_id,
            input_type="text",
            output_type="speech",
            language=request.language,
            input_data=request.text,
            output_data=result.get("audio_url", ""),
            confidence=1.0,
            processing_time_ms=result.get("processing_time_ms"),
        )
    except Exception as e:
        logger.warning(f"Failed to log translation: {e}")

    # ── Response ─────────────────────────────────────────────
    return TextToSpeechResponse(
        audio_url=result.get("audio_url", ""),
        text=request.text,
        duration_seconds=result.get("duration_seconds"),
        processing_time_ms=result.get("processing_time_ms", 0),
    )


@router.get(
    "/text-to-speech/engines",
    summary="List available TTS engines",
)
async def list_tts_engines():
    """Return list of available text-to-speech engines."""
    return {
        "available_engines": tts_service.available_engines,
        "default": (
            tts_service.available_engines[0]
            if tts_service.available_engines
            else None
        ),
    }
