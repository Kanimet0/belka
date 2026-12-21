
import { useState } from "react";
import "./App.css";
import GameTable from "./components/GameTable";

function generateRoomCode() {
  const chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
  let code = "";

  for (let i = 0; i < 4; i++) {
    code += chars[Math.floor(Math.random() * chars.length)];
  }

  return `BELKA-${code}`;
}

function App() {
  const [playerName, setPlayerName] = useState("");
  const [joinCode, setJoinCode] = useState("");
  const [roomCode, setRoomCode] = useState("");
  const [screen, setScreen] = useState("home");
  const [joinOpen, setJoinOpen] = useState(false);
  const [message, setMessage] = useState("");
  const [copied, setCopied] = useState(false);

  function createRoom() {
    if (!playerName.trim()) {
      setMessage("Please enter your name first.");
      return;
    }

    setMessage("");
    setRoomCode(generateRoomCode());
    setScreen("lobby");
    setCopied(false);
  }

  function joinRoom(event) {
    event.preventDefault();

    if (!playerName.trim()) {
      setMessage("Please enter your name first.");
      return;
    }

    const code = joinCode.trim().toUpperCase();

    if (!code) {
      setMessage("Please enter a room code.");
      return;
    }

    setMessage("");
    setRoomCode(code);
    setScreen("lobby");
    setCopied(false);
  }

  async function copyRoomCode() {
    try {
      await navigator.clipboard.writeText(roomCode);
      setCopied(true);
    } catch {
      setMessage("Could not copy the room code.");
    }
  }

  function returnHome() {
    setScreen("home");
    setJoinOpen(false);
    setMessage("");
  }

  if (screen === "table") {
  return (
    <GameTable
      playerName={playerName.trim() || "You"}
      onExit={() => setScreen("lobby")}
    />
  );
}

  if (screen === "lobby") {
    return (
      <div className="app-shell">
        <header className="navbar">
          <button className="brand" onClick={returnHome}>
            <span className="brand-icon">♣</span>
            BELKA
          </button>

          <span className="online-label">
            <span className="status-dot" />
            ROOM PREVIEW
          </span>
        </header>

        <main className="lobby-page">
          <div className="lobby-heading">
            <div className="eyebrow">MULTIPLAYER</div>
            <h1>Game lobby</h1>
            <p>Invite your friends and get ready to play.</p>
          </div>

          <section className="room-card">
            <div className="room-code-header">
              <div>
                <div className="eyebrow">ROOM CODE</div>
                <h2>{roomCode}</h2>
              </div>

              <button
                className="copy-button"
                onClick={copyRoomCode}
              >
                {copied ? "Copied ✓" : "Copy code"}
              </button>
            </div>

            <div className="lobby-divider" />

            <h3>Players <span>1 / 4</span></h3>

            <div className="player-list">
              {[0, 1, 2, 3].map((seat) => (
                <div className="player-slot" key={seat}>
                  <div className="player-avatar">
                    {seat === 0
                      ? playerName.trim().charAt(0).toUpperCase()
                      : "?"}
                  </div>

                  <div className="player-info">
                    <strong>
                      {seat === 0
                        ? playerName
                        : "Waiting for player"}
                    </strong>
                    <span>
                      {seat === 0 ? "You · Host" : "Empty seat"}
                    </span>
                  </div>

                  {seat === 0 ? (
                    <span className="ready-badge">HOST</span>
                  ) : (
                    <span className="waiting-badge">WAITING</span>
                  )}
                </div>
              ))}
            </div>

            <button
              className="primary-button"
              onClick={() => setScreen("table")}
            >
              Open table preview →
            </button>

            <p className="preview-note">
              This is a local interface preview. Real room creation
              and joining will work after we connect the backend.
            </p>
          </section>

          <button className="back-button" onClick={returnHome}>
            ← Back to main menu
          </button>
        </main>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <header className="navbar">
        <button className="brand" onClick={returnHome}>
          <span className="brand-icon">♣</span>
          BELKA
        </button>

        <div className="navbar-right">
          <span className="online-label">
            <span className="status-dot" />
            BETA VERSION
          </span>
        </div>
      </header>

      <main className="home-page">
        <section className="hero">
          <div className="hero-content">
            {/* <div className="eyebrow">
              <span className="eyebrow-line" />
              THE CLASSIC KAZAKH CARD GAME
            </div> */}

            <h1>
              Four players.
              <br />
              <span>Two teams.</span>
              <br />
              One winner.
            </h1>

            <p className="hero-description">
              Gather your friends, play your cards wisely,
              and collect as many eyes as possible.
              Welcome to Belka.
            </p>

            <div className="hero-suits">
              <span className="suit-black">♣</span>
              <span className="suit-red">♥</span>
              <span className="suit-black">♠</span>
              <span className="suit-red">♦</span>
            </div>

            <div className="player-input-group">
              <label htmlFor="player-name">YOUR PLAYER NAME</label>
              <input
                id="player-name"
                type="text"
                maxLength={18}
                placeholder="Enter your name"
                value={playerName}
                onChange={(e) => {
                  setPlayerName(e.target.value);
                  setMessage("");
                }}
              />
            </div>

            {message && (
              <div className="error-message">{message}</div>
            )}

            <div className="action-buttons">
              <button
                className="primary-button"
                onClick={createRoom}
              >
                <span>＋</span> Create a room
              </button>

              <button
                className="secondary-button"
                onClick={() => {
                  setJoinOpen(!joinOpen);
                  setMessage("");
                }}
              >
                Join a room <span>→</span>
              </button>
            </div>

            {joinOpen && (
              <form className="join-form" onSubmit={joinRoom}>
                <label htmlFor="room-code">ENTER ROOM CODE</label>

                <div className="join-form-row">
                  <input
                    id="room-code"
                    type="text"
                    placeholder="BELKA-XXXX"
                    value={joinCode}
                    onChange={(e) =>
                      setJoinCode(e.target.value.toUpperCase())
                    }
                  />

                  <button type="submit" className="primary-button">
                    Join
                  </button>
                </div>
              </form>
            )}

            <div className="hero-footer">
              <span>♠</span> 4 PLAYERS
              <span className="footer-separator">·</span>
              2 TEAMS
              <span className="footer-separator">·</span>
              32 CARDS
            </div>
          </div>

          <div className="hero-visual">
            <div className="table-glow" />

            <div className="game-table">
              <div className="table-inner">
                <div className="table-label">BELKA</div>

                <div className="table-center">
                  <div className="demo-card demo-top">
                    <span>A</span>
                    <strong className="red-text">♥</strong>
                  </div>

                  <div className="demo-card demo-left">
                    <span>J</span>
                    <strong>♣</strong>
                  </div>

                  <div className="demo-card demo-right">
                    <span>10</span>
                    <strong>♠</strong>
                  </div>
                </div>

                <div className="table-trump">
                  TRUMP <strong>♣ CLUBS</strong>
                </div>
              </div>

              <div className="table-player player-top">
                <div className="mini-avatar">S</div>
                <span>Shera</span>
              </div>

              <div className="table-player player-left">
                <div className="mini-avatar">A</div>
                <span>Aza</span>
              </div>

              <div className="table-player player-right">
                <div className="mini-avatar">M</div>
                <span>Myrza</span>
              </div>

              <div className="table-player player-bottom">
                <div className="mini-avatar">K</div>
                <span>You</span>
              </div>
            </div>

            <div className="floating-suit floating-one">♠</div>
            <div className="floating-suit floating-two">♥</div>
            <div className="floating-suit floating-three">♦</div>
          </div>
        </section>

        <section className="features">
          <div className="feature">
            <span className="feature-icon">♟</span>
            <div>
              <strong>Team strategy</strong>
              <p>Work together with your teammate.</p>
            </div>
          </div>

          <div className="feature">
            <span className="feature-icon">♠</span>
            <div>
              <strong>Classic rules</strong>
              <p>32 cards and four powerful Jacks.</p>
            </div>
          </div>

          <div className="feature">
            <span className="feature-icon">♛</span>
            <div>
              <strong>Play with friends</strong>
              <p>Gather four players around one table.</p>
            </div>
          </div>
        </section>
      </main>

      <footer className="site-footer">
        <span>BELKA © 2026</span>
        <span>MADE WITH ♡ FOR CARD GAME LOVERS</span>
      </footer>
    </div>
  );
}

export default App;
