
const SUIT_SYMBOLS = {
  CLUBS: "♣",
  SPADES: "♠",
  HEARTS: "♥",
  DIAMONDS: "♦",
  Clubs: "♣",
  Spades: "♠",
  Hearts: "♥",
  Diamonds: "♦",
};

const RANK_LABELS = {
  7: "7",
  8: "8",
  9: "9",
  10: "10",
  11: "J",
  12: "Q",
  13: "K",
  14: "A",
  SEVEN: "7",
  EIGHT: "8",
  NINE: "9",
  TEN: "10",
  JACK: "J",
  QUEEN: "Q",
  KING: "K",
  ACE: "A",
};

export default function PlayingCard({
  card,
  selected = false,
  disabled = false,
  variant = "hand",
  onClick,
}) {
  const suit = SUIT_SYMBOLS[card.suit] ?? card.suit;
  const rank = RANK_LABELS[card.rank] ?? card.rank;

  const isRed = suit === "♥" || suit === "♦";
  const color = isRed ? "#c83e3e" : "#202821";

  return (
    <button
      type="button"
      className={[
        "playing-card",
        `card-${variant}`,
        isRed ? "red-card" : "black-card",
        selected ? "selected-card" : "",
      ].join(" ")}
      onClick={onClick}
      disabled={disabled}
      aria-label={`${rank} of ${suit}`}
      aria-pressed={selected}
    >
      <svg
        className="card-art"
        viewBox="0 0 140 200"
        role="img"
        aria-hidden="true"
      >
        <defs>
          <linearGradient
            id="card-paper"
            x1="0"
            y1="0"
            x2="1"
            y2="1"
          >
            <stop offset="0%" stopColor="#fffefa" />
            <stop offset="100%" stopColor="#eeede3" />
          </linearGradient>
        </defs>

        {/* Card background */}
        <rect
          x="3"
          y="3"
          width="134"
          height="194"
          rx="11"
        //   fill="url(#card-paper)"
          fill="#fffefa"
          stroke="#d3d0c6"
          strokeWidth="2"
        />

        {/* Inner border */}
        <rect
          x="8"
          y="8"
          width="124"
          height="184"
          rx="8"
          fill="none"
          stroke="#e5e1d7"
          strokeWidth="1"
        />

        {/* Top-left rank */}
        <text
          x="15"
          y="34"
          fontFamily="Georgia, serif"
          fontSize="27"
          fontWeight="bold"
          fill={color}
        >
          {rank}
        </text>

        {/* Top-left suit */}
        <text
          x="15"
          y="55"
          fontSize="19"
          fill={color}
        >
          {suit}
        </text>

        {/* Central suit */}
        <text
          x="70"
          y="130"
          fontSize="76"
          textAnchor="middle"
          fill={color}
        >
          {suit}
        </text>

        {/* Bottom-right mirrored corner */}
        <g transform="rotate(180 70 100)">
          <text
            x="15"
            y="34"
            fontFamily="Georgia, serif"
            fontSize="27"
            fontWeight="bold"
            fill={color}
          >
            {rank}
          </text>

          <text
            x="15"
            y="55"
            fontSize="19"
            fill={color}
          >
            {suit}
          </text>
        </g>
      </svg>
    </button>
  );
}
