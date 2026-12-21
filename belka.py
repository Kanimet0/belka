from enum import Enum
from enum import IntEnum
from dataclasses import dataclass
import random



class Suit(Enum):
    CLUBS = "Clubs"
    SPADES = "Spades"
    HEARTS = "Hearts"
    DIAMONDS = "Diamonds"

class Rank(IntEnum):
    SEVEN = 7
    EIGHT = 8
    NINE = 9
    TEN = 10
    JACK = 11
    QUEEN = 12
    KING = 13
    ACE = 14

@dataclass(frozen=True)
class Card:
    rank: Rank
    suit: Suit

card = Card(Rank.ACE, Suit.CLUBS)

def make_deck() -> list[Card]:
    """Return the 32-card Belka deck (7 through Ace, excluding 6s)."""
    ranks = (
        Rank.SEVEN,
        Rank.EIGHT,
        Rank.NINE,
        Rank.TEN,
        Rank.JACK,
        Rank.QUEEN,
        Rank.KING,
        Rank.ACE,
    )
    return [Card(rank, suit) for suit in Suit for rank in ranks]

deck = make_deck()

rng = random.Random(42)
rng.shuffle(deck)


hands = [
    deck[0:8],
    deck[8:16],
    deck[16:24],
    deck[24:32]
]