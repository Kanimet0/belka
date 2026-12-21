
    
  
from contextlib import ExitStack

from fastapi.testclient import TestClient

import server


def _read_until(websocket, predicate, limit=20):
    for _ in range(limit):
        message = websocket.receive_json()
        if predicate(message):
            return message
    raise AssertionError("Expected WebSocket message was not received")


def test_four_player_room_starts_and_keeps_hands_private():
    server.rooms.clear()

    # Keep all four WebSocket sessions on the TestClient's shared AnyIO portal.
    # Without the TestClient context manager, each socket can get its own portal;
    # broadcasting between those portals can deadlock in this synchronous test.
    with TestClient(server.app) as client:
        host_response = client.post("/api/rooms", json={"player_name": "Koko", "target_eyes": 12})
        assert host_response.status_code == 200
        credentials = [host_response.json()]
        room_code = credentials[0]["room_code"]

        for name in ("Alice", "Bob", "David"):
            response = client.post(f"/api/rooms/{room_code}/join", json={"player_name": name})
            assert response.status_code == 200
            credentials.append(response.json())

        with ExitStack() as stack:
            sockets = [
                stack.enter_context(client.websocket_connect(f"/ws/{room_code}"))
                for item in credentials
            ]

            for websocket, item in zip(sockets, credentials):
                websocket.send_json({"type": "authenticate", "token": item["player_token"]})
            for websocket in sockets:
                # Authentication is followed by the first personalized room snapshot.
                initial = websocket.receive_json()
                assert initial["type"] == "room_state"