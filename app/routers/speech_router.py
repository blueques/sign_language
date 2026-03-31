"""
Speech-to-Text endpoint — accepts audio file uploads
and returns transcribed text.

Endpoint:
  POST /api/speech-to-text  — Audio file → Text
"""

from fastapi import (
    APIRouter, Depends, UploadFile, File,
    HTTPException, status, Query,
)
from sqlalchemy.orm import Session
from loguru import logger

from app.database import get_db
from app.models.schemas import SpeechToTextResponse, ErrorResponse
from app.models.user import User
from app.services.speech_service import speech_service
from app.services.translation_log_service import translation_log_service
from app.middleware.auth_middleware import get_current_user_optional
from app.utils.file_handler import save_audio_upload, delete_file

router = APIRouter(prefix="/api", tags=["Speech-to-Text"])


@router.post(
    "/speech-to-text",
    response_model=SpeechToTextResponse,
    summary="Convert audio to text",
    responses={
        400: {"model": ErrorResponse},
        413: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
async def speech_to_text(
    audio: UploadFile = File(
        ...,
        description="Audio file (WAV, MP3, OGG, FLAC, WebM)",
    ),
    engine: str = Query(
        None,
        description="STT engine: 'vosk' (offline) or 'google' (online). Auto-selects if omitted.",
        enum=["vosk", "google"],
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    """
    Upload an audio file and receive transcribed text.

    Supported formats: WAV, MP3, OGG, FLAC, WebM.
    Auto-converts to 16kHz mono WAV internally.

    **Engines:**
    - `vosk` — Offline, fast, good accuracy (requires model download)
    - `google` — Online, free tier, excellent accuracy
    - Omit to auto-select best available engine.
    """
    # ── Save upload ──────────────────────────────────────────
    try:
        file_path, relative_url = await save_audio_upload(audio)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to save audio upload: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save audio file: {str(e)}",
        )

    # ── Transcribe ───────────────────────────────────────────
    try:
        result = speech_service.transcribe(file_path, engine=engine)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Transcription failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Transcription failed: {str(e)}",
        )
    finally:
        # Clean up uploaded file after processing
        delete_file(file_path)

    # ── Log translation ──────────────────────────────────────
    user_id = current_user.id if current_user else None
    try:
        translation_log_service.log_translation(
            db=db,
            user_id=user_id,
            input_type="speech",
            output_type="text",
            language="en",
            input_data=relative_url,
            output_data=result.get("text", ""),
            confidence=result.get("confidence"),
            processing_time_ms=result.get("processing_time_ms"),
        )
    except Exception as e:
        logger.warning(f"Failed to log translation: {e}")

    # ── Response ─────────────────────────────────────────────
    return SpeechToTextResponse(
        text=result.get("text", ""),
        confidence=result.get("confidence"),
        language="en",
        processing_time_ms=result.get("processing_time_ms", 0),
        words=result.get("words"),
    )


@router.get(
    "/speech-to-text/engines",
    summary="List available STT engines",
)
async def list_engines():
    """Return list of available speech-to-text engines."""
    return {
        "available_engines": speech_service.available_engines,
        "default": (
            speech_service.available_engines[0]
            if speech_service.available_engines
            else None
        ),
    }
