"""
Real-time collaboration WebSocket endpoint and room management.

Endpoints:
  WebSocket /api/live/{room_code}  — Join real-time meeting room
  POST      /api/live/rooms        — Create a new room
  GET       /api/live/rooms        — List active rooms
  GET       /api/live/rooms/{code} — Get room details
  DELETE    /api/live/rooms/{code} — Delete a room
  GET       /api/live/stats        — Service statistics
"""

import json
from datetime import datetime
from typing import Optional

from fastapi import (
    APIRouter, Depends, WebSocket, WebSocketDisconnect,
    HTTPException, status, Query,
)
from sqlalchemy.orm import Session
from loguru import logger

from app.database import get_db
from app.models.schemas import (
    MeetingRoomCreate, MeetingRoomResponse, ErrorResponse,
)
from app.models.user import User
from app.services.collaboration_service import collaboration_service
from app.services.speech_service import speech_service
from app.services.text_to_sign_service import text_to_sign_service
from app.services.tts_service import tts_service
from app.middleware.auth_middleware import (
    get_current_user,
    get_current_user_optional,
    decode_access_token,
)

router = APIRouter(prefix="/api/live", tags=["Live Collaboration"])


# ── REST Endpoints for Room Management ───────────────────────

@router.post(
    "/rooms",
    summary="Create a new meeting room",
    status_code=status.HTTP_201_CREATED,
)
async def create_room(
    room_data: MeetingRoomCreate,
    current_user: User = Depends(get_current_user_optional),
):
    """
    Create a new real-time collaboration room.
    Returns a room code that participants can use to join via WebSocket.
    """
    user_id = current_user.id if current_user else None

    room = collaboration_service.create_room(
        name=room_data.name,
        created_by=user_id,
        max_participants=room_data.max_participants,
    )

    return {
        "room_code": room.code,
        "name": room.name,
        "max_participants": room.max_participants,
        "websocket_url": f"/api/live/{room.code}",
        "created_at": datetime.utcnow().isoformat(),
    }


@router.get(
    "/rooms",
    summary="List active meeting rooms",
)
async def list_rooms():
    """Return all active meeting rooms with participant counts."""
    return {
        "rooms": collaboration_service.list_rooms(),
        "total": len(collaboration_service.list_rooms()),
    }


@router.get(
    "/rooms/{room_code}",
    summary="Get meeting room details",
)
async def get_room(room_code: str):
    """Get details for a specific meeting room."""
    room = collaboration_service.get_room(room_code)
    if room is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Room '{room_code}' not found",
        )

    return {
        "room_code": room.code,
        "name": room.name,
        "participant_count": room.participant_count,
        "max_participants": room.max_participants,
        "is_full": room.is_full,
        "participants": [
            {
                "username": p.username,
                "language": p.language,
                "user_id": p.user_id,
            }
            for p in room.participants.values()
        ],
        "created_at": datetime.fromtimestamp(room.created_at).isoformat(),
    }


@router.delete(
    "/rooms/{room_code}",
    summary="Delete a meeting room",
)
async def delete_room(
    room_code: str,
    current_user: User = Depends(get_current_user),
):
    """Delete a meeting room. Only the creator or any authenticated user can delete."""
    room = collaboration_service.get_room(room_code)
    if room is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Room '{room_code}' not found",
        )

    success = collaboration_service.delete_room(room_code)
    return {"message": "Room deleted", "success": success}


@router.get(
    "/stats",
    summary="Get collaboration service statistics",
)
async def get_stats():
    """Return real-time collaboration statistics."""
    return collaboration_service.get_stats()


# ── WebSocket Endpoint ───────────────────────────────────────

@router.websocket("/{room_code}")
async def websocket_endpoint(
    websocket: WebSocket,
    room_code: str,
    token: Optional[str] = Query(None),
    username: str = Query("Anonymous"),
    language: str = Query("ASL"),
):
    """
    WebSocket endpoint for real-time collaboration.

    **Connection URL:**
    ```
    ws://host/api/live/{room_code}?token=JWT&username=Name&language=ASL
    ```

    **Message format (JSON):**
    ```json
    {
        "type": "chat|sign_data|audio_data|translation_request|heartbeat|language_change",
        "content": "message content or data",
        "language": "ASL"
    }
    ```

    **Message types:**
    - `chat` — Text chat message, broadcast to all
    - `sign_data` — Sign animation data relay
    - `audio_data` — Audio transcription relay
    - `translation_request` — Request live translation
    - `heartbeat` — Keep connection alive
    - `language_change` — Change participant's language

    **Incoming system messages:**
    - `system` — User join/leave notifications
    - `room_state` — Full room state on connect
    - `heartbeat_ack` — Heartbeat acknowledgment
    - `translation` — Translation results
    """
    # ── Authenticate (optional) ──────────────────────────────
    user_id = None
    if token:
        token_data = decode_access_token(token)
        if token_data and token_data.user_id:
            user_id = token_data.user_id
            if token_data.username:
                username = token_data.username

    # ── Connect to room ──────────────────────────────────────
    participant = await collaboration_service.connect(
        websocket=websocket,
        room_code=room_code,
        user_id=user_id,
        username=username,
        language=language,
    )

    if participant is None:
        return  # Connection rejected (room full)

    participant_key = f"{user_id or id(websocket)}"

    # ── Message loop ─────────────────────────────────────────
    try:
        while True:
            raw_message = await websocket.receive_text()

            # ── Handle translation requests inline ───────────
            try:
                msg = json.loads(raw_message)
                msg_type = msg.get("type", "chat")

                if msg_type == "translation_request":
                    await _handle_translation_request(
                        room_code, participant_key, msg
                    )
                    continue
            except json.JSONDecodeError:
                pass

            # ── Regular message handling ─────────────────────
            await collaboration_service.handle_message(
                room_code, participant_key, raw_message
            )

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: {username} from {room_code}")
    except Exception as e:
        logger.error(f"WebSocket error for {username} in {room_code}: {e}")
    finally:
        await collaboration_service.disconnect(room_code, participant_key)


async def _handle_translation_request(
    room_code: str,
    sender_key: str,
    message: dict,
):
    """
    Handle inline translation requests within a WebSocket session.

    Supports:
    - text_to_sign: Convert chat text to sign animation
    - text_to_speech: Convert chat text to audio
    """
    translation_type = message.get("translation_type", "")
    content = message.get("content", "")
    language = message.get("language", "ASL")

    try:
        if translation_type == "text_to_sign" and content:
            result = text_to_sign_service.convert(
                text=content, language=language
            )
            translated = {
                "signs": [s.model_dump() for s in result.signs],
                "total_duration_ms": result.total_duration_ms,
            }
            await collaboration_service.relay_translation(
                room_code, sender_key,
                "text_to_sign", content, translated,
            )

        elif translation_type == "text_to_speech" and content:
            result = tts_service.synthesize(text=content)
            await collaboration_service.relay_translation(
                room_code, sender_key,
                "text_to_speech", content,
                {"audio_url": result.get("audio_url", "")},
            )

    except Exception as e:
        logger.error(f"Live translation failed: {e}")
        await collaboration_service.relay_translation(
            room_code, sender_key,
            "error", content,
            {"error": str(e)},
        )
