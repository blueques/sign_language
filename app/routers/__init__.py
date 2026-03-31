from app.routers.auth_router import router as auth_router
from app.routers.speech_router import router as speech_router
from app.routers.text_to_sign_router import router as text_to_sign_router
from app.routers.sign_to_text_router import router as sign_to_text_router
from app.routers.tts_router import router as tts_router
from app.routers.language_router import router as language_router
from app.routers.live_router import router as live_router
from app.routers.history_router import router as history_router

__all__ = [
    "auth_router",
    "speech_router",
    "text_to_sign_router",
    "sign_to_text_router",
    "tts_router",
    "language_router",
    "live_router",
    "history_router",
]
