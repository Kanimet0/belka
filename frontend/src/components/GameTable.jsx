
import { useState } from "react";
import PlayingCard from "./PlayingCard";

const initialHand = [
  { id: "A-H", rank: "A", suit: "♥" },
  { id: "10-H", rank: "10", suit: "♥" },
  { id: "J-C", rank: "J", suit: "♣" },
  { id: "K-S", rank: "K", suit: "♠" },
  { id: "Q-D", rank: "Q", suit: "♦" },
  { id: "9-H", rank: "9", suit: "♥" },
  { id: "8-C", rank: "8", suit: "♣" },
  { id: "7-S", rank: "7", suit: "♠" },
];

const initialTrick = [
  {
    id: "played-top",
    rank: "10",
    suit: "♥",
    playedBy: "top",
  },
  {
    id: "played-left",
    rank: "K",
    suit: "♥",
    playedBy: "left",
  },
  {
    id: "played-right",
    rank: "Q",
    suit: "♥",
    playedBy: "right",
  },
];

function PlayerSeat({
  position,
  name,
  initial,
  playerNumber,
  team,
  cardCount,
  active = false,
  isYou = false,
}) {
  return (
    <div
      className={[
        "player-seat",
        `seat-${position}`,
        active ? "seat-active" : "",
        isYou ? "seat-you" : "",
      ].join(" ")}
    >
      <div className="seat-avatar">{initial}</div>

      <div className="seat-information">
        <strong>{name}</strong>
        <span>
          P{playerNumber} · TEAM {team}
        </span>
      </div>

      {isYou ? (
        <span className="turn-indicator">
          {active ? "YOUR TURN" : "PLAYED"}
        </span>
      ) : (
        <div className="seat-card-count">
          <div className="tiny-card-stack">
            <span />
            <span />
            <span />
          </div>
          <span>{cardCount}</span>
        </div>
      )}
    </div>
  );
}

export default function GameTable({ playerName = "You", onExit }) {
  const [hand, setHand] = useState(initialHand);
  const [playedCards, setPlayedCards] = useState(initialTrick);
  const [selectedCardId, setSelectedCardId] = useState(null);
  const [message, setMessage] = useState(
    "Three players have played. Choose a card."
  );

  const selectedCard = hand.find(
    (card) => card.id === selectedCardId
  );

  const hasPlayed = playedCards.some(
    (card) => card.playedBy === "bottom"
  );

  function selectCard(card) {
    if (hasPlayed) return;

    setSelectedCardId((previous) =>
      previous === card.id ? null : card.id
    );

    setMessage(`${card.rank}${card.suit} selected.`);
  }

  function playSelectedCard() {
    if (!selectedCard || hasPlayed) return;

    setPlayedCards((previous) => [
      ...previous,
      {
        ...selectedCard,
        playedBy: "bottom",
      },
    ]);

    setHand((previous) =>
      previous.filter((card) => card.id !== selectedCard.id)
    );

    setSelectedCardId(null);
    setMessage(
      "Your card has been placed. This is a visual preview, not a complete game."
    );
  }

  function resetDemo() {
    setHand(initialHand);
    setPlayedCards(initialTrick);
    setSelectedCardId(null);
    setMessage("Three players have played. Choose a card.");
  }

  const players = [
    {
      position: "top",
      name: "Shera",
      initial: "s",
      playerNumber: 3,
      team: "A",
      cardCount: 7,
    },
    {
      position: "left",
      name: "Aza",
      initial: "A",
      playerNumber: 2,
      team: "B",
      cardCount: 7,
    },
    {
      position: "right",
      name: "Myrza",
      initial: "M",
      playerNumber: 4,
      team: "B",
      cardCount: 7,
    },
  ];

  return (
    <div className="game-screen">
      <header className="game-header">
        <button className="game-brand" onClick={onExit}>
          <span>♣</span> BELKA
        </button>

        <div className="game-header-center">
          <span className="live-dot" />
          GAME PREVIEW
        </div>

        <button className="exit-button" onClick={onExit}>
          ← Lobby
        </button>
      </header>

      <main className="game-main">

        {/* Game information */}

        <section className="game-information">
          <div>
            <span className="game-eyebrow">MATCH IN PROGRESS</span>
            <h1>The table</h1>
            <p>Deal 1 · Trick 1</p>
          </div>

          <div className="score-panel">
            <div className="team-score">
              <span>TEAM A</span>
              <strong>0</strong>
            </div>

            <div className="score-divider">:</div>

            <div className="team-score">
              <span>TEAM B</span>
              <strong>0</strong>
            </div>
          </div>
        </section>

        {/* Trump information */}

        <div className="game-status-bar">
          <div className="trump-display">
            <span>TRUMP SUIT</span>
            <strong>♣ CLUBS</strong>
          </div>

          <div className="turn-display">
            <span className="live-dot" />
            {hasPlayed ? "CARD PLAYED" : "YOUR TURN"}
          </div>
        </div>

        {/* Main table */}

        
        {/* Table and players */}

        <section className="table-stage">

        {/* Top player */}
        {players.filter(p => p.position === "top").map(player => (
            <PlayerSeat
            key={player.position}
            {...player}
            active={false}
            />
        ))}

        {/* Left player */}
        {players.filter(p => p.position === "left").map(player => (
            <PlayerSeat
            key={player.position}
            {...player}
            active={false}
            />
        ))}

        {/* Right player */}
        {players.filter(p => p.position === "right").map(player => (
            <PlayerSeat
            key={player.position}
            {...player}
            active={false}
            />
        ))}

        {/* Your player */}
        <PlayerSeat
            position="bottom"
            name={playerName}
            initial={playerName.charAt(0).toUpperCase()}
            playerNumber={1}
            team="A"
            cardCount={hand.length}
            active={!hasPlayed}
            isYou={true}
        />

        {/* Actual felt table */}
        <div className="table-surface">

            <div className="table-inner-border" />

            <div className="table-center-decoration">
            <span>BELKA</span>
            <span>♣ ♥ ♠ ♦</span>
            </div>

            {/* Current trick */}
            <div className="trick-area">
            <div className="trick-label">CURRENT TRICK</div>

            {playedCards.map((card) => (
                <div
                key={card.id}
                className={`trick-position trick-${card.playedBy}`}
                >
                <PlayingCard
                    card={card}
                    variant="trick"
                    disabled={true}
                />
                </div>
            ))}

            {playedCards.length < 4 && (
                <div className="empty-card-slot">
                YOUR CARD
                </div>
            )}
            </div>

        </div>
        </section>


        {/* Your hand */}

        <section className="hand-panel">
          <div className="hand-header">
            <div>
              <span className="game-eyebrow">YOUR HAND</span>
              <h2>Choose your card</h2>
            </div>

            <span className="hand-count">
              {hand.length} CARDS
            </span>
          </div>

          <div className="hand-cards">
            {hand.map((card) => (
              <PlayingCard
                key={card.id}
                card={card}
                selected={selectedCardId === card.id}
                disabled={hasPlayed}
                onClick={() => selectCard(card)}
              />
            ))}
          </div>

          <div className="hand-controls">
            <div className="selection-message" aria-live="polite">
              <span className="selection-dot" />
              {message}
            </div>

            <div className="hand-buttons">
              <button
                className="reset-demo-button"
                onClick={resetDemo}
              >
                Reset demo
              </button>

              <button
                className="play-card-button"
                onClick={playSelectedCard}
                disabled={!selectedCard || hasPlayed}
              >
                {hasPlayed ? "Card played ✓" : "Play selected card →"}
              </button>
            </div>
          </div>
        </section>

        <p className="demo-disclaimer">
          DEMO MODE · Card selection is interactive, but game rules
          and multiplayer synchronization are not connected yet.
        </p>

      </main>
    </div>
  );
}
