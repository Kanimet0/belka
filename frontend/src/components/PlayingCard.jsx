export default function PlayingCard({
    card,
    disabled = false,
    onPlay
}) {
    const isRed =
        card.suit === "♥" || card.suit === "♦";

    return (
        <button
            className={`playing-card ${isRed ? "red" : "black"}`}
            disabled={disabled}
            onClick={() => onPlay(card)}
        >
            <span className="card-rank">
                {card.rank}
            </span>

            <span className="card-suit">
                {card.suit}
            </span>
        </button>
    );
}