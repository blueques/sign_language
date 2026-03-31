"""
Text-to-Sign Language endpoint — accepts text and returns
sign language animation data (JSON frames for a 3D avatar).

Endpoint:
  POST /api/text-to-sign  — Text → Sign animation data
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from loguru import logger

from app.database import get_db
from app.models.schemas import (
    TextToSignRequest, TextToSignResponse, ErrorResponse,
)
from app.models.user import User
from app.services.text_to_sign_service import text_to_sign_service
from app.services.translation_log_service import translation_log_service
from app.middleware.auth_middleware import get_current_user_optional

router = APIRouter(prefix="/api", tags=["Text-to-Sign Language"])


@router.post(
    "/text-to-sign",
    response_model=TextToSignResponse,
    summary="Convert text to sign language animation",
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
async def text_to_sign(
    request: TextToSignRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    """
    Convert text into sign language animation data.

    Returns a sequence of animation frames, each containing:
    - **sign**: Name of the sign or fingerspelled letter
    - **hand_landmarks**: Position and shape data for hands
    - **body_landmarks**: Movement instructions
    - **facial_expression**: Required facial expression
    - **duration_ms**: How long to display this frame

    **Languages:** ASL (American Sign Language), KSL (Kenyan Sign Language)

    Unknown words are automatically fingerspelled letter-by-letter.
    Multi-word phrases (e.g., "thank you") are matched as single signs.
    """
    if not request.text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Text cannot be empty",
        )

    # ── Resolve language ─────────────────────────────────────
    language = request.language
    if current_user and not request.language:
        language = current_user.language_preference

    # ── Convert ──────────────────────────────────────────────
    try:
        result = text_to_sign_service.convert(
            text=request.text,
            language=language,
            speed=request.speed,
        )
    except Exception as e:
        logger.error(f"Text-to-sign conversion failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Conversion failed: {str(e)}",
        )

    # ── Log translation ──────────────────────────────────────
    user_id = current_user.id if current_user else None
    try:
        translation_log_service.log_translation(
            db=db,
            user_id=user_id,
            input_type="text",
            output_type="sign_animation",
            language=language,
            input_data=request.text,
            output_data=f"{len(result.signs)} frames, {result.total_duration_ms}ms",
            confidence=1.0,
            processing_time_ms=result.processing_time_ms,
        )
    except Exception as e:
        logger.warning(f"Failed to log translation: {e}")

    return result


@router.get(
    "/text-to-sign/supported-words",
    summary="List supported sign language words",
)
async def supported_words():
    """
    Return lists of words that have direct sign mappings
    for each supported language. Words not in this list
    will be fingerspelled.
    """
    words = text_to_sign_service.supported_words
    return {
        "languages": {
            lang: {
                "word_count": len(word_list),
                "words": sorted(word_list),
            }
            for lang, word_list in words.items()
        }
    }
