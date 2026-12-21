# Белка (Belka) — Online Card Game

A browser-based version of **Belka**, a four-player trick-taking card game popular in Kazakhstan. The project is being built as a learning project, with the long-term goal of supporting private online rooms, human multiplayer, and strategic AI opponents.

> **Project status:** Work in progress. The Python rules engine and FastAPI room/WebSocket backend are implemented. The React interface is a visual prototype and is not yet fully wired to the backend. Creating a room, joining friends, and playing a complete online match are the next integration milestones.

## Links

- **GitHub repository:** https://github.com/Kanimet0/belka
- **Frontend:** https://kanimet0.github.io/belka/
- **Backend:** https://belka-uz9o.onrender.com/
- **API documentation:** https://belka-uz9o.onrender.com/docs
- **Backend health check:** https://belka-uz9o.onrender.com/health

The frontend and backend are deployed separately. The public frontend is currently a prototype; deployment does not yet mean that online multiplayer is ready to play.

---

## Features

### Python game engine

The rules engine in `belka_engine.py` includes:

- A 32-card deck: 7, 8, 9, 10, J, Q, K, A in all four suits.
- Shuffling and dealing eight cards to each of four players.
- Two teams: seats 0 and 2 versus seats 1 and 3.
- The four Jacks are always trump, with the fixed order J♣ > J♠ > J♥ > J♦.
- Cards of the selected trump suit are also trump.
- Legal-move validation, including following the led suit or trump when required.
- Trick resolution, point collection, and match scoring.
- Dynamic seat-to-suit assignment based on the player who initially receives J♣.
- Match targets of 6, 8, or 12 eyes.
- Personalized round-state serialization that reveals only the requesting player's hand.

### FastAPI backend

`server.py` provides the first version of the online game backend:

- Create a room and receive a room code and player token.
- Join an existing room using its code.
- Support up to four player seats.
- Authenticate WebSocket connections with player tokens.
- Track ready and connected states.
- Let the host start a game when all four players are connected and ready.
- Accept card-play requests and validate them through the Python engine.
- Broadcast an individual, privacy-preserving game-state snapshot to each connected player.
- Start the next deal after a completed round.

Rooms are currently stored in server memory. They are lost when the server process restarts or is redeployed. Persistent storage and robust reconnection are future improvements.

### React frontend

The React + Vite frontend currently includes:

- A dark emerald-green visual theme.
- Main menu and lobby preview.
- Responsive card-table layout with four player positions.
- SVG-based playing cards.
- Card selection and basic demo animations.
- A network utility module in `frontend/src/network.js` for HTTP room requests and WebSocket connections.

**Current limitation:** `App.jsx` still simulates room creation/joining, and `GameTable.jsx` still uses sample cards and players. The next frontend milestone is to connect these screens to the real FastAPI endpoints and replace demo state with the personalized WebSocket state.

---

## Technology stack

| Part | Technology |
|---|---|
| Game rules and match logic | Python |
| Backend API | FastAPI |
| Real-time communication | WebSockets |
| Frontend | React |
| Frontend tooling | Vite |
| Styling | CSS |
| Frontend hosting | GitHub Pages |
| Backend hosting | Render |
| Tests | pytest and Python `unittest` |

## Project structure

```text
belka/
├── .github/
│   └── workflows/
│       └── deploy.yml          # GitHub Pages deployment workflow
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   │   ├── GameTable.jsx
│   │   │   └── PlayingCard.jsx
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   ├── main.jsx
│   │   └── network.js
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.js
├── tests/
│   ├── test_belka_engine.py
│   └── test_server.py
├── belka.py                    # Original deck/card experiment
├── belka_engine.py             # Main Belka rules engine
├── server.py                   # FastAPI API and WebSocket server
├── requirements.txt            # Backend dependencies
├── requirements-dev.txt        # Test dependencies
├── .gitignore
└── README.md
```

---

## Belka rules used by this project

The implementation follows the house rules confirmed for this project. Local variants of Belka may differ.

### Players, teams, and cards

- Four players, playing in two teams.
- Seats 0 and 2 are teammates; seats 1 and 3 are teammates.
- The engine's table orientation is seat 0 = bottom, seat 1 = left, seat 2 = across/top, and seat 3 = right.
- Each player receives eight cards from a 32-card deck.

### Card points

| Card | Points |
|---|---:|
| Ace | 11 |
| 10 | 10 |
| King | 4 |
| Queen | 3 |
| Jack | 2 |
| 9, 8, 7 | 0 |
| **Total per deal** | **120** |

### Card strength and trumps

Ordinary cards are ordered:

`A > 10 > K > Q > 9 > 8 > 7`

All four Jacks are trump in every deal. Their fixed hierarchy is:

`J♣ > J♠ > J♥ > J♦`

Cards in the selected trump suit are also trump.

### First deal and permanent suit mapping

- Seat 0 starts every deal.
- Clubs are trump in the first deal.
- The player who initially receives J♣ is assigned Clubs.
- Their teammate across is assigned Spades.
- Their left neighbour is assigned Hearts.
- Their right neighbour is assigned Diamonds.
- This mapping stays fixed for the rest of the match.
- In later deals, the seat holding J♣ determines the trump suit through that permanent mapping.

### Eyes and match scoring

- The winner of the first deal receives 2 eyes.
- In later deals, a winning score of 61–90 points earns 1 base eye; 91–120 earns 2 base eyes.
- The J♣ bonus and tie carryover are handled by `BelkaGame.finish_round()`.
- A 60–60 tie creates a 2-eye carryover. Consecutive ties do not increase it; the next deal with a winner awards the carried 2 eyes to that team.
- A team that wins all eight tricks and collects all 120 points achieves a naked win.
- The match target can be 6, 8, or 12 eyes.

For the exact implementation, see `belka_engine.py` and its tests.

---

## Local development setup

These instructions are for macOS/Linux and assume the repository has been cloned or downloaded.

### Prerequisites

- Python 3.10 or newer.
- Node.js and npm (use a current Node.js LTS release compatible with the Vite version in `frontend/package.json`).
- Git (optional but recommended).

### 1. Clone the repository

```bash
git clone https://github.com/Kanimet0/belka.git
cd belka
```

If you already have the project on your computer, open a terminal in the project root instead.

### 2. Set up the Python backend

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install backend dependencies:

```bash
python -m pip install -r requirements.txt
```

Start the API server from the project root:

```bash
uvicorn server:app --reload --port 8000
```

Useful local URLs:

- API root: http://localhost:8000/
- Health check: http://localhost:8000/health
- Interactive API docs: http://localhost:8000/docs

The backend imports `belka_engine.py`, so keep it in the project root next to `server.py`.

### 3. Set up the React frontend

Open a second terminal and move into the frontend directory:

```bash
cd frontend
npm install
```

Create `frontend/.env.local` for local development:

```env
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000
```

Start Vite:

```bash
npm run dev
```

Open the local URL printed by Vite. Because the Vite config uses `/belka/` as its base path, the local page may be available at:

http://localhost:5173/belka/

Restart the Vite server after changing environment variables.

### 4. Run the tests

From the project root, activate the virtual environment and install the development dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

Run all tests:

```bash
python -m pytest tests -v
```

The WebSocket test uses FastAPI's `TestClient` as a context manager. Keep all test WebSocket connections inside that context; otherwise, synchronous test clients may create separate AnyIO portals and cause cross-connection broadcasts to hang.

---

## Backend API and WebSocket protocol

### HTTP endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/` | API service information |
| `GET` | `/health` | Health check |
| `POST` | `/api/rooms` | Create a room |
| `POST` | `/api/rooms/{room_code}/join` | Join a room |
| `GET` | `/docs` | Interactive FastAPI documentation |

Example room creation request:

```json
{
  "player_name": "Koko",
  "target_eyes": 12
}
```

The response contains the room code, player token, assigned seat, and host status. Treat the player token as a secret: it grants access to that player's seat.

### WebSocket connection

Connect to:

```text
ws://localhost:8000/ws/{room_code}
```

For the deployed backend, use `wss://` instead of `ws://`.

The first WebSocket message must authenticate the player:

```json
{
  "type": "authenticate",
  "token": "PLAYER_TOKEN_FROM_ROOM_ENDPOINT"
}
```

After authentication, the server sends a personalized `room_state` snapshot. The current server understands these client message types:

| Message type | Purpose |
|---|---|
| `authenticate` | Authenticate the connection (first message) |
| `ready` | Set the player's ready status |
| `start_game` | Start the match (host only; all four must be connected and ready) |
| `play_card` | Submit a card ID for the current turn |
| `start_next_round` | Start the next deal (host only, after the round ends) |
| `heartbeat` | Keep the connection active |

Example card-play message:

```json
{
  "type": "play_card",
  "card_id": "ACE_HEARTS"
}
```

The server validates turns and legal moves. The browser should not optimistically alter the authoritative hand or trick; it should wait for the next server snapshot.

### Private hands

The server sends a separate state snapshot to each seat. A player's snapshot includes their own hand, while other players' hands remain hidden. Do not change this to a shared full-state broadcast.

---

## Deployment

### Frontend: GitHub Pages

The frontend is built and deployed using `.github/workflows/deploy.yml`.

The Vite config currently sets:

```js
base: '/belka/'
```

For GitHub Pages, the repository's Pages source should be set to **GitHub Actions**:

1. Open repository **Settings → Pages**.
2. Under **Build and deployment**, select **GitHub Actions**.
3. Push changes to `main`, or manually run the deployment workflow.

The production build needs these Vite environment variables at build time:

```env
VITE_API_URL=https://belka-uz9o.onrender.com
VITE_WS_URL=wss://belka-uz9o.onrender.com
```

These are public endpoint URLs, not secrets. Configure them as GitHub Actions variables or inject them into the workflow build step. Vite variables are compiled into the frontend bundle.

### Backend: Render

The backend is deployed as a Python web service.

Typical Render settings:

**Build command**

```bash
pip install -r requirements.txt
```

**Start command**

```bash
uvicorn server:app --host 0.0.0.0 --port $PORT
```

Set this environment variable in Render:

```env
FRONTEND_ORIGINS=https://kanimet0.github.io
```

`server.py` reads `FRONTEND_ORIGINS` (plural) to configure allowed browser origins. Local Vite origins are also allowed by the current server configuration.

### Hosting limitations

- Render's free service may sleep when idle, so the first request after inactivity can be delayed.
- Active rooms are stored in memory and are lost if the backend restarts or redeploys.
- There is currently no persistent database or account system.
- Do not put player tokens or other secrets in frontend source code, public repositories, or URLs.

---

## Roadmap

- [x] Implement the core Python card and scoring rules.
- [x] Implement the FastAPI room and WebSocket backend foundation.
- [x] Build the React visual prototype and card-table interface.
- [ ] Connect Create Room and Join Room in React to the real HTTP endpoints.
- [ ] Build a live lobby with real players, readiness, connection status, and host controls.
- [ ] Replace sample cards with the viewer's real hand from the server.
- [ ] Connect card selection to server-side move validation.
- [ ] Display real tricks, trick winners, round summaries, and match results.
- [ ] Test a complete match with four separate browser sessions/devices.
- [ ] Improve reconnection handling and room persistence.
- [ ] Add a random legal-move bot.
- [ ] Add heuristic bots using card counting and teammate-aware strategy.
- [ ] Experiment with Monte Carlo planning and imperfect-information search.
- [ ] Explore reinforcement learning and self-play.

## Contributing and development notes

This is an actively developed personal project. The architecture intentionally keeps the rules engine independent from the React interface so the same Python game logic can be used for local testing, online multiplayer, and AI agents.

When changing game rules, update or add tests in `tests/`. When changing the WebSocket protocol, update both the backend and frontend network layer and verify that each player receives only their own private hand.

## License

A license has not yet been selected. Until one is added to the repository, do not assume that the source code is available for unrestricted reuse or redistribution.
