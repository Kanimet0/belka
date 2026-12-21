"""Belka rules engine for a four-player, two-team game.

Seat convention used by the engine:
    0 = first player / bottom
    1 = player's left / left side
    2 = partner across / top
    3 = player's right / right side

Teams are (0, 2) and (1, 3).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, IntEnum
import random
from typing import Optional


class Suit(str, Enum):
    CLUBS = "Clubs"
    SPADES = "Spades"
    HEARTS = "Hearts"
    DIAMONDS = "Diamonds"

    @property
    def symbol(self) -> str:
        return {
            Suit.CLUBS: "♣",
            Suit.SPADES: "♠",
            Suit.HEARTS: "♥",
            Suit.DIAMONDS: "♦",
        }[self]


class Rank(IntEnum):
    SEVEN = 7
    EIGHT = 8
    NINE = 9
    TEN = 10
    JACK = 11
    QUEEN = 12
    KING = 13
    ACE = 14

    @property
    def label(self) -> str:
        return {
            Rank.JACK: "J",
            Rank.QUEEN: "Q",
            Rank.KING: "K",
            Rank.ACE: "A",
        }.get(self, str(int(self)))


CARD_POINTS = {
    Rank.ACE: 11,
    Rank.TEN: 10,
    Rank.KING: 4,
    Rank.QUEEN: 3,
    Rank.JACK: 2,
    Rank.SEVEN: 0,
    Rank.EIGHT: 0,
    Rank.NINE: 0,
}

# Higher number means stronger ordinary card.
ORDINARY_STRENGTH = {
    Rank.SEVEN: 0,
    Rank.EIGHT: 1,
    Rank.NINE: 2,
    Rank.QUEEN: 3,
    Rank.KING: 4,
    Rank.TEN: 5,
    Rank.ACE: 6,
}

# This order is fixed and independent of the selected trump suit.
JACK_STRENGTH = {
    Suit.DIAMONDS: 0,
    Suit.HEARTS: 1,
    Suit.SPADES: 2,
    Suit.CLUBS: 3,
}


@dataclass(frozen=True, order=True)
class Card:
    rank: Rank
    suit: Suit

    @property
    def points(self) -> int:
        return CARD_POINTS[self.rank]

    @property
    def id(self) -> str:
        return f"{self.rank.name}_{self.suit.name}"

    @property
    def rank_label(self) -> str:
        return self.rank.label

    @property
    def suit_symbol(self) -> str:
        return self.suit.symbol

    def to_dict(self) -> dict[str, str | int]:
        return {
            "id": self.id,
            "rank": self.rank_label,
            "rank_name": self.rank.name,
            "suit": self.suit_symbol,
            "suit_name": self.suit.name,
            "points": self.points,
        }


def make_deck() -> list[Card]:
    """Create the 32 cards used in Belka."""
    return [Card(rank, suit) for suit in Suit for rank in Rank]


def card_points(card: Card) -> int:
    return card.points


def is_trump(card: Card, trump_suit: Suit) -> bool:
    """Every Jack is trump; all cards of the selected suit are also trump."""
    return card.rank == Rank.JACK or card.suit == trump_suit


def jack_of_clubs() -> Card:
    return Card(Rank.JACK, Suit.CLUBS)


def team_for_seat(seat: int) -> int:
    if seat not in range(4):
        raise ValueError("Seat must be 0, 1, 2, or 3")
    return seat % 2


def assign_seat_suits(jack_clubs_owner: int) -> dict[int, Suit]:
    """Assign suits relative to the original J♣ holder.

    The J♣ holder is Clubs; the partner across is Spades; their left
    neighbour is Hearts; their right neighbour is Diamonds.

    Seat order: 0 bottom, 1 left, 2 top/across, 3 right.
    """
    if jack_clubs_owner not in range(4):
        raise ValueError("J♣ owner must be seat 0, 1, 2, or 3")

    owner = jack_clubs_owner
    return {
        owner: Suit.CLUBS,
        (owner + 2) % 4: Suit.SPADES,
        (owner + 1) % 4: Suit.HEARTS,
        (owner + 3) % 4: Suit.DIAMONDS,
    }


@dataclass(frozen=True)
class PlayedCard:
    seat: int
    card: Card


@dataclass(frozen=True)
class TrickResult:
    winner_seat: int
    winner_team: int
    cards: tuple[PlayedCard, ...]
    points: int


@dataclass(frozen=True)
class RoundResult:
    round_number: int
    team_points: tuple[int, int]
    tricks_won: tuple[int, int]
    winner_team: Optional[int]
    base_eyes: int
    jack_bonus: int
    rollover_eyes_used: int
    eyes_awarded: int
    naked_win: bool
    match_winner: Optional[int]


class IllegalMove(ValueError):
    """Raised when a player attempts a move that breaks the rules."""


class RoundState:
    def __init__(
        self,
        round_number: int,
        hands: list[list[Card]],
        trump_suit: Suit,
        leader: int,
        jack_clubs_owner: int,
    ) -> None:
        if len(hands) != 4 or any(len(hand) != 8 for hand in hands):
            raise ValueError("A round must begin with four hands of eight cards")
        self.round_number = round_number
        self.hands = [list(hand) for hand in hands]
        self.trump_suit = trump_suit
        self.leader = leader
        self.current_player = leader
        self.jack_clubs_owner = jack_clubs_owner
        self.current_trick: list[PlayedCard] = []
        self.team_points = [0, 0]
        self.tricks_won = [0, 0]
        self.completed_tricks = 0
        self.last_trick_result: Optional[TrickResult] = None

    @property
    def is_complete(self) -> bool:
        return self.completed_tricks == 8

    def legal_cards(self, seat: int) -> list[Card]:
        if seat not in range(4):
            raise ValueError("Seat must be 0, 1, 2, or 3")
        hand = self.hands[seat]
        if not hand:
            return []
        if not self.current_trick:
            return list(hand)

        led_card = self.current_trick[0].card
        if is_trump(led_card, self.trump_suit):
            required = [card for card in hand if is_trump(card, self.trump_suit)]
        else:
            required = [
                card for card in hand
                if card.suit == led_card.suit and not is_trump(card, self.trump_suit)
            ]
        return required if required else list(hand)

    def _find_trick_winner(self, plays: list[PlayedCard]) -> int:
        if len(plays) != 4:
            raise ValueError("A trick must contain exactly four cards")

        led_suit = plays[0].card.suit
        trump_plays = [play for play in plays if is_trump(play.card, self.trump_suit)]

        if trump_plays:
            def trump_key(play: PlayedCard) -> tuple[int, int]:
                card = play.card
                if card.rank == Rank.JACK:
                    return (2, JACK_STRENGTH[card.suit])
                return (1, ORDINARY_STRENGTH[card.rank])

            return max(trump_plays, key=trump_key).seat

        led_suit_plays = [play for play in plays if play.card.suit == led_suit]
        return max(
            led_suit_plays,
            key=lambda play: ORDINARY_STRENGTH[play.card.rank],
        ).seat

    def play_card(self, seat: int, card: Card) -> Optional[TrickResult]:
        if self.is_complete:
            raise IllegalMove("This round has already finished")
        if seat != self.current_player:
            raise IllegalMove(f"It is seat {self.current_player}'s turn, not seat {seat}'s")
        if card not in self.hands[seat]:
            raise IllegalMove("That card is not in this player's hand")
        legal = self.legal_cards(seat)
        if card not in legal:
            raise IllegalMove("You must follow suit or play trump when required")

        self.hands[seat].remove(card)
        self.current_trick.append(PlayedCard(seat, card))

        if len(self.current_trick) < 4:
            self.current_player = (seat + 1) % 4
            return None

        plays = list(self.current_trick)
        winner_seat = self._find_trick_winner(plays)
        winner_team = team_for_seat(winner_seat)
        points = sum(play.card.points for play in plays)
        self.team_points[winner_team] += points
        self.tricks_won[winner_team] += 1
        self.completed_tricks += 1

        result = TrickResult(
            winner_seat=winner_seat,
            winner_team=winner_team,
            cards=tuple(plays),
            points=points,
        )
        self.last_trick_result = result
        self.current_trick = []
        self.leader = winner_seat
        self.current_player = winner_seat
        return result


class BelkaGame:
    """Match controller. All state is kept in Python, not in the browser."""

    def __init__(self, target_eyes: int = 12, seed: Optional[int] = None) -> None:
        if target_eyes not in (6, 8, 12):
            raise ValueError("Target eyes must be 6, 8, or 12")
        self.target_eyes = target_eyes
        self.rng = random.Random(seed)
        self.round_number = 0
        self.eyes = [0, 0]
        self.rollover_eyes = 0
        self.seat_suit_mapping: Optional[dict[int, Suit]] = None
        self.current_round: Optional[RoundState] = None
        self.last_round_result: Optional[RoundResult] = None
        self.winner_team: Optional[int] = None

    def start_round(self) -> RoundState:
        if self.winner_team is not None:
            raise ValueError("The match has already finished")
        if self.current_round is not None:
            if not self.current_round.is_complete:
                raise ValueError("The current round has not finished")
            if (
                self.last_round_result is None
                or self.last_round_result.round_number != self.current_round.round_number
            ):
                raise ValueError("Score the completed round before starting another")

        self.round_number += 1
        deck = make_deck()
        self.rng.shuffle(deck)
        hands = [deck[i * 8:(i + 1) * 8] for i in range(4)]

        owner = next(
            seat for seat, hand in enumerate(hands)
            if jack_of_clubs() in hand
        )

        if self.round_number == 1:
            # Mapping is learned from the first deal and remains fixed.
            self.seat_suit_mapping = assign_seat_suits(owner)
            trump_suit = Suit.CLUBS
        else:
            assert self.seat_suit_mapping is not None
            trump_suit = self.seat_suit_mapping[owner]

        # The designated first player (seat 0) opens every new deal.
        self.current_round = RoundState(
            round_number=self.round_number,
            hands=hands,
            trump_suit=trump_suit,
            leader=0,
            jack_clubs_owner=owner,
        )
        return self.current_round

    def finish_round(self) -> RoundResult:
        state = self.current_round
        if state is None or not state.is_complete:
            raise ValueError("The current round is not complete")
        if self.last_round_result is not None and self.last_round_result.round_number == state.round_number:
            raise ValueError("This round has already been scored")

        points = tuple(state.team_points)
        tricks = tuple(state.tricks_won)

        if points[0] == points[1]:
            # House rule: carry two eyes; another consecutive tie does not add more.
            self.rollover_eyes = max(self.rollover_eyes, 2)
            result = RoundResult(
                round_number=state.round_number,
                team_points=points,
                tricks_won=tricks,
                winner_team=None,
                base_eyes=0,
                jack_bonus=0,
                rollover_eyes_used=0,
                eyes_awarded=0,
                naked_win=False,
                match_winner=None,
            )
            self.last_round_result = result
            return result

        winner = 0 if points[0] > points[1] else 1
        loser = 1 - winner

        if state.round_number == 1:
            base_eyes = 2
        else:
            winning_points = points[winner]
            base_eyes = 1 if winning_points <= 90 else 2

        jack_bonus = 0
        if state.round_number >= 2 and team_for_seat(state.jack_clubs_owner) == loser:
            jack_bonus = 1

        rollover_used = self.rollover_eyes
        eyes_awarded = base_eyes + jack_bonus + rollover_used
        self.eyes[winner] += eyes_awarded
        self.rollover_eyes = 0

        naked = tricks[winner] == 8 and points[winner] == 120
        if naked or self.eyes[winner] >= self.target_eyes:
            self.winner_team = winner

        result = RoundResult(
            round_number=state.round_number,
            team_points=points,
            tricks_won=tricks,
            winner_team=winner,
            base_eyes=base_eyes,
            jack_bonus=jack_bonus,
            rollover_eyes_used=rollover_used,
            eyes_awarded=eyes_awarded,
            naked_win=naked,
            match_winner=self.winner_team,
        )
        self.last_round_result = result
        return result


def serialize_round_state(state: RoundState, viewer_seat: int) -> dict:
    """Return a safe view of a round: only viewer_seat's hand is revealed."""
    if viewer_seat not in range(4):
        raise ValueError("Viewer seat must be 0, 1, 2, or 3")

    return {
        "round_number": state.round_number,
        "trump_suit": state.trump_suit.name,
        "trump_symbol": state.trump_suit.symbol,
        "current_player": state.current_player,
        "leader": state.leader,
        "completed_tricks": state.completed_tricks,
        "team_points": list(state.team_points),
        "tricks_won": list(state.tricks_won),
        "hand": [card.to_dict() for card in state.hands[viewer_seat]],
        "card_counts": [len(hand) for hand in state.hands],
        "current_trick": [
            {
                "seat": play.seat,
                "card": play.card.to_dict(),
            }
            for play in state.current_trick
        ],
        "legal_card_ids": [card.id for card in state.legal_cards(viewer_seat)]
        if state.current_player == viewer_seat else [],
        "is_complete": state.is_complete,
    }
