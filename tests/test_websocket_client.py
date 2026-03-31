"""
Interactive WebSocket test client for manual testing.

Usage:
    python tests/test_websocket_client.py [room_code] [username]

Example:
    python tests/test_websocket_client.py TESTROOM Alice
"""

import sys
import json
import asyncio
import websockets
from datetime import datetime


async def main():
    room_code = sys.argv[1] if len(sys.argv) > 1 else "TESTROOM"
    username = sys.argv[2] if len(sys.argv) > 2 else "TestUser"

    uri = f"ws://localhost:8000/api/live/{room_code}?username={username}&language=ASL"

    print(f"\n{'='*50}")
    print(f"  WebSocket Test Client")
    print(f"  Room: {room_code}")
    print(f"  User: {username}")
    print(f"  URI:  {uri}")
    print(f"{'='*50}\n")

    async with websockets.connect(uri) as ws:
        print("[Connected] Type messages and press Enter.")
        print("[Commands] /quit  /sign <text>  /tts <text>  /lang <ASL|KSL>\n")

        async def receiver():
            """Listen for incoming messages."""
            try:
                async for message in ws:
                    try:
                        data = json.loads(message)
                        msg_type = data.get("type", "unknown")
                        sender = data.get("sender_name", "?")
                        content = data.get("content", "")
                        ts = data.get("timestamp", "")

                        if msg_type == "system":
                            print(f"\n  [SYSTEM] {content}")
                        elif msg_type == "room_state":
                            participants = content.get("participants", [])
                            names = [p["username"] for p in participants]
                            print(f"\n  [ROOM STATE] Participants: {', '.join(names)}")
                        elif msg_type == "chat":
                            print(f"\n  [{sender}] {content}")
                        elif msg_type == "translation":
                            ttype = content.get("translation_type", "")
                            print(f"\n  [TRANSLATION:{ttype}] {content}")
                        elif msg_type == "heartbeat_ack":
                            pass  # silent
                        else:
                            print(f"\n  [{msg_type}] {data}")

                    except json.JSONDecodeError:
                        print(f"\n  [RAW] {message}")

            except websockets.ConnectionClosed:
                print("\n[Disconnected]")

        async def sender():
            """Read user input and send messages."""
            loop = asyncio.get_event_loop()

            while True:
                try:
                    user_input = await loop.run_in_executor(
                        None, lambda: input("")
                    )

                    if not user_input:
                        continue

                    if user_input.strip() == "/quit":
                        print("Disconnecting...")
                        await ws.close()
                        return

                    if user_input.startswith("/sign "):
                        text = user_input[6:]
                        msg = {
                            "type": "translation_request",
                            "translation_type": "text_to_sign",
                            "content": text,
                            "language": "ASL",
                        }
                    elif user_input.startswith("/tts "):
                        text = user_input[5:]
                        msg = {
                            "type": "translation_request",
                            "translation_type": "text_to_speech",
                            "content": text,
                        }
                    elif user_input.startswith("/lang "):
                        lang = user_input[6:].strip().upper()
                        msg = {
                            "type": "language_change",
                            "language": lang,
                        }
                    else:
                        msg = {
                            "type": "chat",
                            "content": user_input,
                        }

                    await ws.send(json.dumps(msg))

                except EOFError:
                    break

        # Run sender and receiver concurrently
        await asyncio.gather(
            receiver(),
            sender(),
            return_exceptions=True,
        )


if __name__ == "__main__":
    asyncio.run(main())
