"""
Real-time WebSocket collaboration service for live meetings.

Features:
  - Room management (create, join, leave)
  - Broadcasting messages to all participants
  - Real-time translation relay (speech → sign, sign → text)
  - Heartbeat / keep-alive
  - Connection state tracking
"""

import asyncio
import time
import json
from datetime import datetime
from typing import Dict, List, Optional, Set, Any
from dataclasses import dataclass, field

from fastapi import WebSocket, WebSocketDisconnect
from loguru import logger

from app.config import settings
from app.utils.helpers import generate_room_code


@dataclass
class Participant:
    """Represents a connected WebSocket participant."""
    websocket: WebSocket
    user_id: Optional[int]
    username: str
    language: str = "ASL"
    joined_at: float = field(default_factory=time.time)
    last_heartbeat: float = field(default_factory=time.time)
    is_active: bool = True


@dataclass
class Room:
    """Represents a collaboration meeting room."""
    code: str
    name: str
    created_by: Optional[int]
    max_participants: int
    participants: Dict[str, Participant] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    message_history: List[Dict[str, Any]] = field(default_factory=list)
    max_history: int = 100

    @property
    def participant_count(self) -> int:
        return len(self.participants)

    @property
    def is_full(self) -> bool:
        return self.participant_count >= self.max_participants


class CollaborationService:
    """
    Manages WebSocket rooms and real-time communication.
    """

    def __init__(self):
        self._rooms: Dict[str, Room] = {}
        self._user_rooms: Dict[int, str] = {}  # user_id → room_code
        self._cleanup_task: Optional[asyncio.Task] = None
        logger.info("CollaborationService initialized")

    # ── Room Management ──────────────────────────────────────

    def create_room(
        self,
        name: Optional[str] = None,
        created_by: Optional[int] = None,
        max_participants: int = 50,
    ) -> Room:
        """Create a new collaboration room."""
        code = generate_room_code()
        while code in self._rooms:
            code = generate_room_code()

        room = Room(
            code=code,
            name=name or f"Room {code}",
            created_by=created_by,
            max_participants=min(
                max_participants,
                settings.WS_MAX_CONNECTIONS_PER_ROOM,
            ),
        )
        self._rooms[code] = room
        logger.info(f"Room created: {code} by user {created_by}")
        return room

    def get_room(self, room_code: str) -> Optional[Room]:
        return self._rooms.get(room_code)

    def list_rooms(self) -> List[Dict[str, Any]]:
        """List all active rooms with participant counts."""
        return [
            {
                "code": room.code,
                "name": room.name,
                "participants": room.participant_count,
                "max_participants": room.max_participants,
                "created_at": room.created_at,
            }
            for room in self._rooms.values()
        ]

    def delete_room(self, room_code: str) -> bool:
        if room_code in self._rooms:
            del self._rooms[room_code]
            logger.info(f"Room deleted: {room_code}")
            return True
        return False

    # ── Connection Management ────────────────────────────────

    async def connect(
        self,
        websocket: WebSocket,
        room_code: str,
        user_id: Optional[int] = None,
        username: str = "Anonymous",
        language: str = "ASL",
    ) -> Optional[Participant]:
        """
        Connect a participant to a room.
        Creates the room if it doesn't exist.
        """
        # Get or create room
        room = self._rooms.get(room_code)
        if room is None:
            room = self.create_room(name=f"Room {room_code}", created_by=user_id)
            self._rooms[room_code] = room

        if room.is_full:
            await websocket.close(code=4003, reason="Room is full")
            return None

        await websocket.accept()

        participant = Participant(
            websocket=websocket,
            user_id=user_id,
            username=username,
            language=language,
        )

        # Use a unique key for the participant
        participant_key = f"{user_id or id(websocket)}"
        room.participants[participant_key] = participant

        if user_id:
            self._user_rooms[user_id] = room_code

        # Notify others
        await self._broadcast(
            room_code,
            {
                "type": "system",
                "content": f"{username} joined the room",
                "sender_name": "System",
                "participant_count": room.participant_count,
                "timestamp": datetime.utcnow().isoformat(),
            },
            exclude_key=participant_key,
        )

        # Send room state to new participant
        await self._send_to_participant(
            participant,
            {
                "type": "room_state",
                "content": {
                    "room_code": room_code,
                    "room_name": room.name,
                    "participants": [
                        {
                            "username": p.username,
                            "language": p.language,
                            "user_id": p.user_id,
                        }
                        for p in room.participants.values()
                    ],
                    "message_history": room.message_history[-20:],
                },
                "timestamp": datetime.utcnow().isoformat(),
            },
        )

        logger.info(
            f"User {username} connected to room {room_code} "
            f"({room.participant_count} participants)"
        )

        return participant

    async def disconnect(
        self,
        room_code: str,
        participant_key: str,
    ):
        """Disconnect a participant from a room."""
        room = self._rooms.get(room_code)
        if room is None:
            return

        participant = room.participants.pop(participant_key, None)
        if participant is None:
            return

        if participant.user_id:
            self._user_rooms.pop(participant.user_id, None)

        # Notify remaining participants
        await self._broadcast(
            room_code,
            {
                "type": "system",
                "content": f"{participant.username} left the room",
                "sender_name": "System",
                "participant_count": room.participant_count,
                "timestamp": datetime.utcnow().isoformat(),
            },
        )

        # Auto-delete empty rooms after some time
        if room.participant_count == 0:
            # Keep room for 5 minutes in case someone rejoins
            asyncio.get_event_loop().call_later(
                300, lambda: self._cleanup_empty_room(room_code)
            )

        logger.info(
            f"User {participant.username} disconnected from {room_code} "
            f"({room.participant_count} remaining)"
        )

    def _cleanup_empty_room(self, room_code: str):
        """Remove a room if it's still empty."""
        room = self._rooms.get(room_code)
        if room and room.participant_count == 0:
            del self._rooms[room_code]
            logger.info(f"Cleaned up empty room: {room_code}")

    # ── Message Handling ─────────────────────────────────────

    async def handle_message(
        self,
        room_code: str,
        participant_key: str,
        raw_message: str,
    ):
        """
        Process an incoming WebSocket message and route it
        to all room participants.
        """
        room = self._rooms.get(room_code)
        if room is None:
            return

        participant = room.participants.get(participant_key)
        if participant is None:
            return

        try:
            message = json.loads(raw_message)
        except json.JSONDecodeError:
            message = {"type": "chat", "content": raw_message}

        # Update heartbeat
        participant.last_heartbeat = time.time()

        msg_type = message.get("type", "chat")

        # ── Handle different message types ───────────────────
        if msg_type == "heartbeat":
            await self._send_to_participant(participant, {
                "type": "heartbeat_ack",
                "timestamp": datetime.utcnow().isoformat(),
            })
            return

        if msg_type == "language_change":
            new_lang = message.get("language", "ASL")
            if new_lang in settings.SUPPORTED_LANGUAGES:
                participant.language = new_lang
                await self._broadcast(room_code, {
                    "type": "system",
                    "content": f"{participant.username} switched to {new_lang}",
                    "sender_name": "System",
                    "timestamp": datetime.utcnow().isoformat(),
                })
            return

        # Build outgoing message
        outgoing = {
            "type": msg_type,
            "content": message.get("content", ""),
            "sender_id": participant.user_id,
            "sender_name": participant.username,
            "sender_language": participant.language,
            "room_code": room_code,
            "timestamp": datetime.utcnow().isoformat(),
        }

        # Store in history
        if msg_type in ("chat", "sign_data", "translation"):
            room.message_history.append(outgoing)
            if len(room.message_history) > room.max_history:
                room.message_history = room.message_history[-room.max_history:]

        # Broadcast to all participants
        await self._broadcast(room_code, outgoing, exclude_key=None)

    # ── Broadcasting ─────────────────────────────────────────

    async def _broadcast(
        self,
        room_code: str,
        message: Dict[str, Any],
        exclude_key: Optional[str] = None,
    ):
        """Send a message to all participants in a room."""
        room = self._rooms.get(room_code)
        if room is None:
            return

        payload = json.dumps(message)
        disconnected = []

        for key, participant in room.participants.items():
            if key == exclude_key:
                continue
            try:
                await participant.websocket.send_text(payload)
            except Exception:
                disconnected.append(key)

        # Clean up disconnected participants
        for key in disconnected:
            await self.disconnect(room_code, key)

    async def _send_to_participant(
        self,
        participant: Participant,
        message: Dict[str, Any],
    ):
        """Send a message to a single participant."""
        try:
            await participant.websocket.send_text(json.dumps(message))
        except Exception as e:
            logger.error(f"Failed to send to {participant.username}: {e}")

    # ── Translation Relay ────────────────────────────────────

    async def relay_translation(
        self,
        room_code: str,
        sender_key: str,
        translation_type: str,
        original: str,
        translated: Any,
    ):
        """
        Broadcast a translation result to all room participants.
        Used when speech-to-sign or sign-to-text is performed in-room.
        """
        room = self._rooms.get(room_code)
        if room is None:
            return

        sender = room.participants.get(sender_key)
        sender_name = sender.username if sender else "Unknown"

        await self._broadcast(room_code, {
            "type": "translation",
            "content": {
                "translation_type": translation_type,
                "original": original,
                "translated": translated,
            },
            "sender_name": sender_name,
            "timestamp": datetime.utcnow().isoformat(),
        })

    # ── Health / Stats ───────────────────────────────────────

    def get_stats(self) -> Dict[str, Any]:
        """Return service statistics."""
        total_participants = sum(
            r.participant_count for r in self._rooms.values()
        )
        return {
            "active_rooms": len(self._rooms),
            "total_participants": total_participants,
            "rooms": self.list_rooms(),
        }

    async def start_cleanup_loop(self):
        """Background task to clean up stale connections."""
        while True:
            await asyncio.sleep(60)
            now = time.time()
            timeout = settings.WS_HEARTBEAT_INTERVAL * 3

            for room_code, room in list(self._rooms.items()):
                stale = [
                    key for key, p in room.participants.items()
                    if now - p.last_heartbeat > timeout
                ]
                for key in stale:
                    logger.warning(
                        f"Removing stale connection {key} from {room_code}"
                    )
                    await self.disconnect(room_code, key)


# Module-level singleton
collaboration_service = CollaborationService()
