"""
Authentication service — user registration, login, session management.
"""

import datetime
from typing import Optional, Tuple

from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from loguru import logger

from app.models.user import User, UserSession
from app.models.schemas import UserCreate, UserLogin, UserResponse, Token
from app.middleware.auth_middleware import (
    hash_password,
    verify_password,
    create_access_token,
    get_token_expiry,
)
from app.config import settings


class AuthService:
    """Handles all authentication operations."""

    @staticmethod
    def register(db: Session, user_data: UserCreate) -> User:
        """Register a new user. Raises 400 if username/email exists."""

        # Check username
        existing = db.query(User).filter(User.username == user_data.username).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Username '{user_data.username}' already taken",
            )

        # Check email
        existing = db.query(User).filter(User.email == user_data.email).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Email '{user_data.email}' already registered",
            )

        # Validate language
        if user_data.language_preference not in settings.SUPPORTED_LANGUAGES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Language must be one of {settings.SUPPORTED_LANGUAGES}",
            )

        new_user = User(
            username=user_data.username,
            email=user_data.email,
            hashed_password=hash_password(user_data.password),
            full_name=user_data.full_name,
            language_preference=user_data.language_preference,
            is_deaf=user_data.is_deaf,
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        logger.info(f"New user registered: {new_user.username} (id={new_user.id})")
        return new_user

    @staticmethod
    def login(db: Session, credentials: UserLogin) -> Token:
        """
        Authenticate user credentials.
        Returns a Token with JWT access_token + user info.
        """
        user = db.query(User).filter(User.username == credentials.username).first()

        if user is None or not verify_password(credentials.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is deactivated",
            )

        # Create JWT
        access_token = create_access_token(
            data={"sub": user.id, "username": user.username}
        )

        # Store session
        session = UserSession(
            user_id=user.id,
            token=access_token,
            expires_at=get_token_expiry(),
        )
        db.add(session)
        db.commit()

        logger.info(f"User logged in: {user.username}")

        return Token(
            access_token=access_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=UserResponse.model_validate(user),
        )

    @staticmethod
    def logout(db: Session, user: User, token: str) -> bool:
        """Invalidate the current session token."""
        session = (
            db.query(UserSession)
            .filter(UserSession.user_id == user.id, UserSession.token == token)
            .first()
        )
        if session:
            session.is_active = False
            db.commit()
            logger.info(f"User logged out: {user.username}")
            return True
        return False

    @staticmethod
    def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
        return db.query(User).filter(User.id == user_id).first()

    @staticmethod
    def update_language_preference(
        db: Session, user: User, language: str
    ) -> User:
        """Update user's sign language preference (ASL or KSL)."""
        if language not in settings.SUPPORTED_LANGUAGES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Language must be one of {settings.SUPPORTED_LANGUAGES}",
            )
        user.language_preference = language
        user.updated_at = datetime.datetime.utcnow()
        db.commit()
        db.refresh(user)
        logger.info(f"User {user.username} language set to {language}")
        return user

    @staticmethod
    def cleanup_expired_sessions(db: Session) -> int:
        """Remove expired session records."""
        now = datetime.datetime.utcnow()
        count = (
            db.query(UserSession)
            .filter(UserSession.expires_at < now)
            .delete(synchronize_session=False)
        )
        db.commit()
        logger.info(f"Cleaned up {count} expired sessions")
        return count
