"""
Translation history and analytics endpoints.

Endpoints:
  GET /api/history        — Get user's translation history
  GET /api/history/stats  — Get translation statistics
"""

from typing import Optional, List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.schemas import TranslationLogResponse
from app.models.user import User
from app.services.translation_log_service import translation_log_service
from app.middleware.auth_middleware import get_current_user

router = APIRouter(prefix="/api/history", tags=["Translation History"])


@router.get(
    "",
    response_model=List[TranslationLogResponse],
    summary="Get translation history",
)
async def get_history(
    limit: int = Query(50, ge=1, le=200, description="Max records to return"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    input_type: Optional[str] = Query(
        None,
        description="Filter by input type",
        enum=["speech", "text", "sign_video"],
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get the authenticated user's translation history.

    Supports pagination and filtering by input type.
    """
    logs = translation_log_service.get_user_history(
        db=db,
        user_id=current_user.id,
        limit=limit,
        offset=offset,
        input_type=input_type,
    )
    return [TranslationLogResponse.model_validate(log) for log in logs]


@router.get(
    "/stats",
    summary="Get translation statistics",
)
async def get_stats(
    days: int = Query(30, ge=1, le=365, description="Number of days to analyze"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get translation statistics for the authenticated user.

    Returns total translations, average confidence,
    average processing time, and breakdown by type.
    """
    stats = translation_log_service.get_stats(
        db=db,
        user_id=current_user.id,
        days=days,
    )
    return stats
