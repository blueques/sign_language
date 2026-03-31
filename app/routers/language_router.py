"""
Language preference endpoints — get/set user's preferred
sign language (ASL or KSL).

Endpoints:
  POST /api/language  — Set language preference
  GET  /api/language  — Get current language preference
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from loguru import logger

from app.database import get_db
from app.models.schemas import (
    LanguagePreference, LanguagePreferenceResponse, ErrorResponse,
)
from app.models.user import User
from app.services.auth_service import AuthService
from app.middleware.auth_middleware import get_current_user
from app.config import settings

router = APIRouter(prefix="/api", tags=["Language Preference"])


@router.post(
    "/language",
    response_model=LanguagePreferenceResponse,
    summary="Set sign language preference",
    responses={400: {"model": ErrorResponse}},
)
async def set_language(
    preference: LanguagePreference,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Set the user's preferred sign language.

    **Supported languages:**
    - **ASL** — American Sign Language
    - **KSL** — Kenyan Sign Language

    This preference is used as the default for all translation
    endpoints when no language parameter is explicitly provided.
    """
    updated_user = AuthService.update_language_preference(
        db, current_user, preference.language
    )

    logger.info(
        f"User {updated_user.username} set language to {preference.language}"
    )

    return LanguagePreferenceResponse(
        language=updated_user.language_preference,
        message=f"Language preference updated to {updated_user.language_preference}",
        supported_languages=settings.SUPPORTED_LANGUAGES,
    )


@router.get(
    "/language",
    response_model=LanguagePreferenceResponse,
    summary="Get current language preference",
)
async def get_language(
    current_user: User = Depends(get_current_user),
):
    """Get the user's current sign language preference."""
    return LanguagePreferenceResponse(
        language=current_user.language_preference,
        message=f"Current language: {current_user.language_preference}",
        supported_languages=settings.SUPPORTED_LANGUAGES,
    )


@router.get(
    "/language/supported",
    summary="List all supported sign languages",
)
async def supported_languages():
    """Return list of all supported sign languages with details."""
    return {
        "supported_languages": settings.SUPPORTED_LANGUAGES,
        "default": settings.DEFAULT_LANGUAGE,
        "details": {
            "ASL": {
                "name": "American Sign Language",
                "region": "United States, Canada",
                "users_worldwide": "~500,000 - 2,000,000",
                "description": "Primary sign language of the US deaf community",
            },
            "KSL": {
                "name": "Kenyan Sign Language",
                "region": "Kenya",
                "users_worldwide": "~600,000",
                "description": "Official sign language of Kenya, recognized in the 2010 constitution",
            },
        },
    }
