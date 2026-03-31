"""
Service for logging all translation activities to the database.
Provides analytics and history retrieval.
"""

import time
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta

from sqlalchemy.orm import Session
from sqlalchemy import func
from loguru import logger

from app.models.user import TranslationLog


class TranslationLogService:
    """Logs and retrieves translation records."""

    @staticmethod
    def log_translation(
        db: Session,
        user_id: Optional[int],
        input_type: str,
        output_type: str,
        language: str,
        input_data: Optional[str] = None,
        output_data: Optional[str] = None,
        confidence: Optional[float] = None,
        processing_time_ms: Optional[float] = None,
    ) -> TranslationLog:
        """Create a translation log entry."""
        log = TranslationLog(
            user_id=user_id,
            input_type=input_type,
            output_type=output_type,
            language=language,
            input_data=input_data[:2000] if input_data else None,
            output_data=output_data[:2000] if output_data else None,
            confidence=confidence,
            processing_time_ms=processing_time_ms,
        )
        db.add(log)
        db.commit()
        db.refresh(log)
        return log

    @staticmethod
    def get_user_history(
        db: Session,
        user_id: int,
        limit: int = 50,
        offset: int = 0,
        input_type: Optional[str] = None,
    ) -> List[TranslationLog]:
        """Get translation history for a specific user."""
        query = db.query(TranslationLog).filter(
            TranslationLog.user_id == user_id
        )
        if input_type:
            query = query.filter(TranslationLog.input_type == input_type)
        return (
            query.order_by(TranslationLog.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_stats(
        db: Session,
        user_id: Optional[int] = None,
        days: int = 30,
    ) -> Dict[str, Any]:
        """Get translation statistics."""
        cutoff = datetime.utcnow() - timedelta(days=days)

        query = db.query(TranslationLog).filter(
            TranslationLog.created_at >= cutoff
        )
        if user_id:
            query = query.filter(TranslationLog.user_id == user_id)

        total = query.count()
        avg_confidence = (
            db.query(func.avg(TranslationLog.confidence))
            .filter(TranslationLog.created_at >= cutoff)
        )
        if user_id:
            avg_confidence = avg_confidence.filter(
                TranslationLog.user_id == user_id
            )
        avg_conf = avg_confidence.scalar() or 0.0

        avg_time = (
            db.query(func.avg(TranslationLog.processing_time_ms))
            .filter(TranslationLog.created_at >= cutoff)
        )
        if user_id:
            avg_time = avg_time.filter(TranslationLog.user_id == user_id)
        avg_t = avg_time.scalar() or 0.0

        # Count by type
        type_counts = {}
        for row in (
            query.with_entities(
                TranslationLog.input_type,
                TranslationLog.output_type,
                func.count(TranslationLog.id),
            )
            .group_by(TranslationLog.input_type, TranslationLog.output_type)
            .all()
        ):
            key = f"{row[0]}_to_{row[1]}"
            type_counts[key] = row[2]

        return {
            "total_translations": total,
            "average_confidence": round(avg_conf, 4),
            "average_processing_time_ms": round(avg_t, 2),
            "by_type": type_counts,
            "period_days": days,
        }


translation_log_service = TranslationLogService()
