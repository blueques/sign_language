"""
Authentication endpoints — register, login, logout, profile.

Endpoints:
  POST /api/auth/register  — Create new account
  POST /api/auth/login     — Get JWT token
  POST /api/auth/logout    — Invalidate session
  GET  /api/auth/me        — Get current user profile
  PUT  /api/auth/me        — Update profile
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from loguru import logger

from app.database import get_db
from app.models.schemas import (
    UserCreate, UserLogin, UserResponse, Token, ErrorResponse,
)
from app.models.user import User
from app.services.auth_service import AuthService
from app.middleware.auth_middleware import (
    get_current_user,
    oauth2_scheme,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    responses={400: {"model": ErrorResponse}},
)
async def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """
    Register a new user account.

    - **username**: Unique username (3-50 chars)
    - **email**: Valid email address
    - **password**: Minimum 6 characters
    - **language_preference**: ASL or KSL (default: ASL)
    - **is_deaf**: Whether user is deaf/hard-of-hearing
    """
    user = AuthService.register(db, user_data)
    return UserResponse.model_validate(user)


@router.post(
    "/login",
    response_model=Token,
    summary="Login and get access token",
    responses={401: {"model": ErrorResponse}},
)
async def login(credentials: UserLogin, db: Session = Depends(get_db)):
    """
    Authenticate with username and password.
    Returns a JWT bearer token valid for 60 minutes.
    """
    return AuthService.login(db, credentials)


@router.post(
    "/login/form",
    response_model=Token,
    summary="Login via OAuth2 form (for Swagger UI)",
    include_in_schema=True,
)
async def login_form(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """
    OAuth2-compatible login endpoint.
    Used by Swagger UI's Authorize button.
    """
    credentials = UserLogin(
        username=form_data.username,
        password=form_data.password,
    )
    return AuthService.login(db, credentials)


@router.post(
    "/logout",
    summary="Logout and invalidate token",
    status_code=status.HTTP_200_OK,
)
async def logout(
    current_user: User = Depends(get_current_user),
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):
    """Invalidate the current session token."""
    success = AuthService.logout(db, current_user, token)
    return {
        "message": "Logged out successfully" if success else "Session not found",
        "success": success,
    }


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user profile",
)
async def get_profile(current_user: User = Depends(get_current_user)):
    """Get the authenticated user's profile information."""
    return UserResponse.model_validate(current_user)


@router.put(
    "/me",
    response_model=UserResponse,
    summary="Update current user profile",
)
async def update_profile(
    full_name: str = None,
    is_deaf: bool = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update the authenticated user's profile fields."""
    if full_name is not None:
        current_user.full_name = full_name
    if is_deaf is not None:
        current_user.is_deaf = is_deaf
    db.commit()
    db.refresh(current_user)
    return UserResponse.model_validate(current_user)
