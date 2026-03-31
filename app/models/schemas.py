"""
Pydantic schemas for request validation and response serialization.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, EmailStr


# ── Authentication ───────────────────────────────────────────

class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, examples=["john_doe"])
    email: EmailStr = Field(..., examples=["john@example.com"])
    password: str = Field(..., min_length=6, max_length=128)
    full_name: Optional[str] = Field(None, max_length=100)
    language_preference: str = Field("ASL", pattern="^(ASL|KSL)$")
    is_deaf: bool = False


class UserLogin(BaseModel):
    username: str = Field(..., examples=["john_doe"])
    password: str = Field(...)


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    full_name: Optional[str]
    language_preference: str
    is_active: bool
    is_deaf: bool
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class TokenData(BaseModel):
    user_id: Optional[int] = None
    username: Optional[str] = None


# ── Speech-to-Text ───────────────────────────────────────────

class SpeechToTextResponse(BaseModel):
    text: str
    confidence: Optional[float] = None
    language: str = "en"
    processing_time_ms: float
    words: Optional[List[Dict[str, Any]]] = None  # word-level timestamps


# ── Text-to-Sign Language ────────────────────────────────────

class TextToSignRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000, examples=["Hello, how are you?"])
    language: str = Field("ASL", pattern="^(ASL|KSL)$")
    output_format: str = Field("animation_data", pattern="^(animation_data|video_url|both)$")
    speed: float = Field(1.0, ge=0.5, le=2.0)


class SignAnimationFrame(BaseModel):
    sign: str
    word: str
    frame_index: int
    duration_ms: int
    hand_landmarks: Optional[Dict[str, Any]] = None
    body_landmarks: Optional[Dict[str, Any]] = None
    facial_expression: Optional[str] = "neutral"
    transition_type: str = "smooth"


class TextToSignResponse(BaseModel):
    original_text: str
    language: str
    signs: List[SignAnimationFrame]
    total_duration_ms: int
    animation_url: Optional[str] = None
    processing_time_ms: float


# ── Sign Language to Text ────────────────────────────────────

class SignToTextResponse(BaseModel):
    text: str
    signs_detected: List[Dict[str, Any]]
    confidence: float
    language: str
    processing_time_ms: float
    audio_url: Optional[str] = None


# ── Text-to-Speech ───────────────────────────────────────────

class TextToSpeechRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000, examples=["Hello, how are you?"])
    language: str = Field("en", examples=["en", "sw"])
    speed: float = Field(1.0, ge=0.5, le=2.0)
    voice: str = Field("default", examples=["default", "male", "female"])


class TextToSpeechResponse(BaseModel):
    audio_url: str
    text: str
    duration_seconds: Optional[float] = None
    processing_time_ms: float


# ── Language Preference ──────────────────────────────────────

class LanguagePreference(BaseModel):
    language: str = Field(..., pattern="^(ASL|KSL)$", examples=["ASL"])


class LanguagePreferenceResponse(BaseModel):
    language: str
    message: str
    supported_languages: List[str]


# ── WebSocket / Live Collaboration ───────────────────────────

class WebSocketMessage(BaseModel):
    type: str = Field(..., examples=["chat", "sign_data", "audio_data", "system"])
    content: Any
    sender_id: Optional[int] = None
    sender_name: Optional[str] = None
    room_code: Optional[str] = None
    language: str = "ASL"
    timestamp: Optional[datetime] = None


class MeetingRoomCreate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    max_participants: int = Field(50, ge=2, le=100)


class MeetingRoomResponse(BaseModel):
    room_code: str
    name: Optional[str]
    is_active: bool
    max_participants: int
    participant_count: int = 0
    created_at: datetime

    class Config:
        from_attributes = True


# ── Translation Log ──────────────────────────────────────────

class TranslationLogResponse(BaseModel):
    id: int
    input_type: str
    output_type: str
    language: str
    input_data: Optional[str]
    output_data: Optional[str]
    confidence: Optional[float]
    processing_time_ms: Optional[float]
    created_at: datetime

    class Config:
        from_attributes = True


# ── General ──────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str = "healthy"
    version: str
    uptime_seconds: float
    database: str = "connected"
    models_loaded: Dict[str, bool] = {}


class ErrorResponse(BaseModel):
    detail: str
    error_code: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
