const API_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");
const WS_URL = (import.meta.env.VITE_WS_URL || "ws://localhost:8000").replace(/\/$/, "");

async function postJson(path, body) {
  let response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch {
    throw new Error("Cannot reach the Belka server. Is FastAPI running?");
  }

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || `Request failed (${response.status})`);
  }
  return data;
}

export function createRoom(playerName, targetEyes = 12) {
  return postJson("/api/rooms", {
    player_name: playerName,
    target_eyes: targetEyes,
  });
}

export function joinRoom(roomCode, playerName) {
  return postJson(`/api/rooms/${encodeURIComponent(roomCode)}/join`, {
    player_name: playerName,
  });
}

export function connectToRoom(roomCode, playerToken, handlers = {}) {
  const url = `${WS_URL}/ws/${encodeURIComponent(roomCode)}`;
  const socket = new WebSocket(url);

  socket.addEventListener("open", () => {
    // Send the room token as the first message, not in the URL.
    socket.send(JSON.stringify({ type: "authenticate", token: playerToken }));
    handlers.onOpen?.();
  });
  socket.addEventListener("message", (event) => {
    try {
      handlers.onMessage?.(JSON.parse(event.data));
    } catch {
      handlers.onError?.("The server sent an unreadable message.");
    }
  });
  socket.addEventListener("close", (event) => {
    handlers.onClose?.(event);
  });
  socket.addEventListener("error", () => {
    handlers.onError?.("WebSocket connection failed.");
  });

  return {
    socket,
    send(message) {
      if (socket.readyState !== WebSocket.OPEN) {
        handlers.onError?.("Not connected to the room yet.");
        return false;
      }
      socket.send(JSON.stringify(message));
      return true;
    },
    close() {
      socket.close();
    },
  };
}
