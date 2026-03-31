"""
Sign Language to Text endpoint — accepts video of sign language
and returns recognized text (optionally with audio).

Endpoint:
  POST /api/sign-to-text  — Video → Text + optional Audio
"""

from fastapi import (
    APIRouter, Depends, UploadFile, File,
    HTTPException, status, Query,
)
from sqlalchemy.orm import Session
from loguru import logger

from app.database import get_db
from app.models.schemas import SignToTextResponse, ErrorResponse
from app.models.user import User
from app.services.sign_to_text_service import sign_to_text_service
from app.services.translation_log_service import translation_log_service
from app.middleware.auth_middleware import get_current_user_optional
from app.utils.file_handler import save_video_upload, delete_file

router = APIRouter(prefix="/api", tags=["Sign Language to Text"])


@router.post(
    "/sign-to-text",
    response_model=SignToTextResponse,
    summary="Convert sign language video to text",
    responses={
        400: {"model": ErrorResponse},
        413: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
async def sign_to_text(
    video: UploadFile = File(
        ...,
        description="Video file of user performing sign language (MP4, AVI, WebM, MOV)",
    ),
    language: str = Query(
        "ASL",
        description="Sign language to recognize",
        enum=["ASL", "KSL"],
    ),
    generate_audio: bool = Query(
        False,
        description="Also generate TTS audio of the recognized text",
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    """
    Upload a video of sign language and receive the recognized text.

    **Process:**
    1. Extracts body/hand landmarks from video frames using MediaPipe
    2. For short clips (≤5 frames): Uses CNN for static sign recognition
    3. For longer clips: Uses LSTM for dynamic sign sequence recognition
    4. Post-processes predictions into coherent text
    5. Optionally generates TTS audio of the result

    **Supported formats:** MP4, AVI, WebM, MOV, MKV

    **Tips for best results:**
    - Good lighting, plain background
    - Hands clearly visible
    - Face the camera directly
    - 2-5 seconds per sign
    """
    # ── Resolve language ─────────────────────────────────────
    if current_user and language == "ASL":
        language = current_user.language_preference

    # ── Save upload ──────────────────────────────────────────
    try:
        file_path, relative_url = await save_video_upload(video)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to save video upload: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save video file: {str(e)}",
        )

    # ── Recognize ────────────────────────────────────────────
    try:
        result = await sign_to_text_service.recognize(
            video_path=file_path,
            language=language,
            generate_audio=generate_audio,
        )
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Sign recognition failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Recognition failed: {str(e)}",
        )
    finally:
        # Clean up uploaded video after processing
        delete_file(file_path)

    # ── Check for errors ─────────────────────────────────────
    if "error" in result:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=result["error"],
        )

    # ── Log translation ──────────────────────────────────────
    user_id = current_user.id if current_user else None
    try:
        translation_log_service.log_translation(
            db=db,
            user_id=user_id,
            input_type="sign_video",
            output_type="text",
            language=language,
            input_data=relative_url,
            output_data=result.get("text", ""),
            confidence=result.get("confidence"),
            processing_time_ms=result.get("processing_time_ms"),
        )
    except Exception as e:
        logger.warning(f"Failed to log translation: {e}")

    # ── Response ─────────────────────────────────────────────
    return SignToTextResponse(
        text=result.get("text", ""),
        signs_detected=result.get("signs_detected", []),
        confidence=result.get("confidence", 0.0),
        language=language,
        processing_time_ms=result.get("processing_time_ms", 0),
        audio_url=result.get("audio_url"),
    )
