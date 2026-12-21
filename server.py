"""FastAPI room server for Belka.

Run locally from the project root:
    uvicorn server:app --reload --port 8000

Requires belka_engine.py in the same directory.

Rooms are held in memory. They disappear when this process restarts, which is
acceptable for the first multiplayer prototype but not for persistent games.
"""
from __future__ import annotations

import asyncio
import os
import secrets
import string
from dataclasses import asdict, dataclass, field
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from belka_engine import (
    BelkaGame,
    IllegalMove,
    RoundState,
    serialize_round_state,
)


def _configured_origins() -> list[str]:
    raw = os.getenv("FRONTEND_ORIGINS", "")
    configured = [item.strip().rstrip("/") for item in raw.split(",") if item.strip()]
    local = ["http://localhost:5173", "http://127.0.0.1:5173"]
    return sorted(set(configured + local))


ALLOWED_ORIGINS = _configured_origins()

app = FastAPI(title="Belka API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


class CreateRoomRequest(BaseModel):
    player_name: str = Field(min_length=1, max_length=18)
    target_eyes: int = Field(default=12, ge=6, le=12)


class JoinRoomRequest(BaseModel):
    player_name: str = Field(min_length=1, max_length=18)


@dataclass
class Player:
    seat: int
    name: str
    token: str
    ready: bool = False
    connected: bool = False


@dataclass
class Room:
    code: str
    host_token: str
    target_eyes: int
    players: dict[int, Player] = field(default_factory=dict)
    sockets: dict[int, WebSocket] = field(default_factory=dict)
    game: BelkaGame | None = None
    last_trick: dict[str, Any] | None = None
    round_summary: dict[str, Any] | None = None
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


rooms: dict[str, Room] = {}


def _clean_name(name: str) -> str:
    cleaned = " ".join(name.split()).strip()
    if not cleaned:
        raise HTTPException(status_code=422, detail="Player name cannot be empty")
    return cleaned[:18]


def _new_room_code() -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    while True:
        suffix = "".join(secrets.choice(alphabet) for _ in range(4))
        code = f"BELKA-{suffix}"
        if code not in rooms:
            return code


def _get_room_or_404(code: str) -> Room:
    normalized = code.strip().upper()
    room = rooms.get(normalized)
    if room is None:
        raise HTTPException(status_code=404, detail="Room not found")
    return room


def _find_player(room: Room, token: str) -> Player | None:
    return next((player for player in room.players.values() if secrets.compare_digest(player.token, token)), None)


def _round_result_dict(result: Any) -> dict[str, Any] | None:
    if result is None:
        return None
    return asdict(result)


def _snapshot(room: Room, viewer_seat: int) -> dict[str, Any]:
    players = []
    state: RoundState | None = room.game.current_round if room.game else None

    for seat in range(4):
        player = room.players.get(seat)
        players.append({
            "seat": seat,
            "name": player.name if player else "Waiting for player",
            "team": "A" if seat in (0, 2) else "B",
            "ready": player.ready if player else False,
            "connected": player.connected if player else False,
            "card_count": len(state.hands[seat]) if state else 0,
        })

    if room.game is None:
        status = "lobby"
        round_view = None
        scores = [0, 0]
        match_winner = None
    else:
        match_winner = room.game.winner_team
        if match_winner is not None:
            status = "finished"
        elif state is not None and state.is_complete:
            status = "round_finished"
        else:
            status = "playing"
        round_view = serialize_round_state(state, viewer_seat) if state else None
        scores = list(room.game.eyes)

    return {
        "type": "room_state",
        "room_code": room.code,
        "status": status,
        "your_seat": viewer_seat,
        "host_seat": 0,
        "players": players,
        "target_eyes": room.target_eyes,
        "team_eyes": scores,
        "round": round_view,
        "last_trick": room.last_trick,
        "round_summary": room.round_summary,
        "match_winner": match_winner,
    }


async def _send_error(websocket: WebSocket, message: str) -> None:
    try:
        await websocket.send_json({"type": "error", "message": message})
    except Exception:
        pass


async def _broadcast(room: Room) -> None:
    """Send a personalized state to each connected seat."""
    stale: list[int] = []
    for seat, websocket in list(room.sockets.items()):
        try:
            await websocket.send_json(_snapshot(room, seat))
        except Exception:
            stale.append(seat)
    for seat in stale:
        room.sockets.pop(seat, None)
        player = room.players.get(seat)
        if player:
            player.connected = False


@app.get("/")
async def root() -> dict[str, str]:
    return {"service": "Belka API", "docs": "/docs", "health": "/health"}


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "Belka server is running"}


@app.post("/api/rooms")
async def create_room(request: CreateRoomRequest) -> dict[str, Any]:
    name = _clean_name(request.player_name)
    if request.target_eyes not in (6, 8, 12):
        raise HTTPException(status_code=422, detail="Target eyes must be 6, 8, or 12")

    code = _new_room_code()
    token = secrets.token_urlsafe(32)
    room = Room(code=code, host_token=token, target_eyes=request.target_eyes)
    room.players[0] = Player(seat=0, name=name, token=token)
    rooms[code] = room

    return {"room_code": code, "player_token": token, "seat": 0, "is_host": True}


@app.post("/api/rooms/{room_code}/join")
async def join_room(room_code: str, request: JoinRoomRequest) -> dict[str, Any]:
    room = _get_room_or_404(room_code)
    name = _clean_name(request.player_name)

    async with room.lock:
        if room.game is not None:
            raise HTTPException(status_code=409, detail="This game has already started")
        free_seats = [seat for seat in range(4) if seat not in room.players]
        if not free_seats:
            raise HTTPException(status_code=409, detail="This room is full")
        seat = free_seats[0]
        token = secrets.token_urlsafe(32)
        room.players[seat] = Player(seat=seat, name=name, token=token)

    return {"room_code": room.code, "player_token": token, "seat": seat, "is_host": False}


@app.websocket("/ws/{room_code}")
async def room_websocket(websocket: WebSocket, room_code: str) -> None:
    normalized = room_code.strip().upper()
    room = rooms.get(normalized)
    if room is None:
        await websocket.close(code=4404, reason="Room not found")
        return

    origin = websocket.headers.get("origin")
    if origin and origin.rstrip("/") not in ALLOWED_ORIGINS:
        await websocket.close(code=4403, reason="Origin not allowed")
        return

    await websocket.accept()
    # Authenticate in the first WebSocket message instead of putting the
    # bearer token in the URL, where it could appear in access logs.
    try:
        auth_message = await asyncio.wait_for(websocket.receive_json(), timeout=10)
    except (asyncio.TimeoutError, WebSocketDisconnect):
        await websocket.close(code=4401, reason="Authentication timed out")
        return

    token = auth_message.get("token") if isinstance(auth_message, dict) else None
    if auth_message.get("type") != "authenticate" or not isinstance(token, str):
        await websocket.close(code=4401, reason="Authentication required")
        return

    player = _find_player(room, token)
    if player is None:
        await websocket.close(code=4401, reason="Invalid player token")
        return

    seat = player.seat

    old_socket = room.sockets.get(seat)
    if old_socket is not None:
        try:
            await old_socket.close(code=4001, reason="Reconnected from another tab")
        except Exception:
            pass

    room.sockets[seat] = websocket
    player.connected = True
    await _broadcast(room)

    try:
        while True:
            message = await websocket.receive_json()
            message_type = message.get("type")

            async with room.lock:
                # A player may have reconnected and replaced this socket.
                if room.sockets.get(seat) is not websocket:
                    break

                if message_type == "heartbeat":
                    await websocket.send_json({"type": "heartbeat_ack"})
                    continue

                if message_type == "ready":
                    if room.game is not None:
                        await _send_error(websocket, "The game has already started")
                        continue
                    player.ready = bool(message.get("ready", False))

                elif message_type == "start_game":
                    if seat != 0:
                        await _send_error(websocket, "Only the room host can start the game")
                        continue
                    if len(room.players) != 4:
                        await _send_error(websocket, "Four players must join before starting")
                        continue
                    if not all(p.ready for p in room.players.values()):
                        await _send_error(websocket, "All four players must be ready")
                        continue
                    if not all(p.connected for p in room.players.values()):
                        await _send_error(websocket, "All four players must be connected")
                        continue
                    if room.game is not None:
                        await _send_error(websocket, "The game has already started")
                        continue

                    room.game = BelkaGame(target_eyes=room.target_eyes)
                    room.game.start_round()
                    room.last_trick = None
                    room.round_summary = None

                elif message_type == "play_card":
                    if room.game is None or room.game.current_round is None:
                        await _send_error(websocket, "The game has not started")
                        continue
                    state = room.game.current_round
                    card_id = message.get("card_id")
                    if not isinstance(card_id, str):
                        await _send_error(websocket, "A card_id is required")
                        continue

                    # Playing the first card of a new trick clears the previous trick display.
                    if not state.current_trick:
                        room.last_trick = None

                    card = next((item for item in state.hands[seat] if item.id == card_id), None)
                    if card is None:
                        await _send_error(websocket, "That card is not in your hand")
                        continue

                    try:
                        trick_result = state.play_card(seat, card)
                    except (IllegalMove, ValueError) as exc:
                        await _send_error(websocket, str(exc))
                        continue

                    if trick_result is not None:
                        room.last_trick = {
                            "cards": [
                                {"seat": play.seat, "card": play.card.to_dict()}
                                for play in trick_result.cards
                            ],
                            "winner_seat": trick_result.winner_seat,
                            "winner_team": trick_result.winner_team,
                            "points": trick_result.points,
                        }

                    if state.is_complete:
                        result = room.game.finish_round()
                        room.round_summary = _round_result_dict(result)

                elif message_type == "start_next_round":
                    if seat != 0:
                        await _send_error(websocket, "Only the host can start the next deal")
                        continue
                    if room.game is None or room.game.current_round is None:
                        await _send_error(websocket, "The match has not started")
                        continue
                    if not room.game.current_round.is_complete:
                        await _send_error(websocket, "The current deal is not complete")
                        continue
                    if room.game.winner_team is not None:
                        await _send_error(websocket, "The match has finished")
                        continue
                    room.game.start_round()
                    room.last_trick = None
                    room.round_summary = None

                else:
                    await _send_error(websocket, "Unknown message type")
                    continue

                await _broadcast(room)

    except WebSocketDisconnect:
        pass
    except Exception as exc:
        await _send_error(websocket, f"Server error: {exc}")
    finally:
        if room.sockets.get(seat) is websocket:
            room.sockets.pop(seat, None)
            player.connected = False
            await _broadcast(room)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("server:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")), reload=True)
