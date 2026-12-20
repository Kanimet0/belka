"""A small, dependency-free implementation of the Kazakh card game Belka.

Run `python belka.py` to play a local four-player pass-and-play game.

Important rule assumptions are documented in README.md. In particular, the
seat-to-trump mapping and first leader are configurable because the rules page
we used does not specify those details completely.
"""

from __future__ import annotations

import random
import sys
from dataclasses import dataclass
from enum import Enum, IntEnum
from typing import Iterable, Optional, Sequence


class Suit(Enum):
    CLUBS = "♣"
    SPADES = "♠"
    HEARTS = "♥"
    DIAMONDS = "♦"


SUIT_ORDER = {
    Suit.CLUBS: 0,
    Suit.SPADES: 1,
    Suit.HEARTS: 2,
    Suit.DIAMONDS: 3,
}


class Rank(IntEnum):
    SEVEN = 7
    EIGHT = 8
    NINE = 9
    TEN = 10
    JACK = 11
    QUEEN = 12
    KING = 13
    ACE = 14


RANK_SYMBOL = {
    Rank.SEVEN: "7",
    Rank.EIGHT: "8",
    Rank.NINE: "9",
    Rank.TEN: "10",
    Rank.JACK: "J",
    Rank.QUEEN: "Q",
    Rank.KING: "K",
    Rank.ACE: "A",
}

# Strength among ordinary cards in the same suit.
ORDINARY_STRENGTH = {
    Rank.SEVEN: 1,
    Rank.EIGHT: 2,
    Rank.NINE: 3,
    Rank.JACK: 4,  # Jacks are handled separately as trumps.
    Rank.QUEEN: 5,
    Rank.KING: 6,
    Rank.TEN: 7,
    Rank.ACE: 8,
}

CARD_POINTS = {
    Rank.SEVEN: 0,
    Rank.EIGHT: 0,
    Rank.NINE: 0,
    Rank.JACK: 2,
    Rank.QUEEN: 3,
    Rank.KING: 4,
    Rank.TEN: 10,
    Rank.ACE: 11,
}

# All Jacks are trumps. The Jack of Clubs is the strongest, followed by
# Spades, Hearts, and Diamonds.
JACK_TRUMP_STRENGTH = {
    Suit.CLUBS: 4,
    Suit.SPADES: 3,
    Suit.HEARTS: 2,
    Suit.DIAMONDS: 1,
}


@dataclass(frozen=True)
class Card:
    rank: Rank
    suit: Suit

    @property
    def points(self) -> int:
        return CARD_POINTS[self.rank]

    def __str__(self) -> str:
        return f"{RANK_SYMBOL[self.rank]}{self.suit.value}"

    def sort_key(self) -> tuple[int, int]:
        # Keep each suit together, strongest ordinary rank first.
        return (SUIT_ORDER[self.suit], -ORDINARY_STRENGTH[self.rank])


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


def is_trump(card: Card, trump_suit: Suit) -> bool:
    """Every Jack is trump; cards of the selected suit are also trump."""
    return card.rank == Rank.JACK or card.suit == trump_suit


def trump_strength(card: Card) -> tuple[int, int]:
    """Comparable strength for trump cards; every Jack beats non-Jack trumps."""
    if card.rank == Rank.JACK:
        return (1, JACK_TRUMP_STRENGTH[card.suit])
    return (0, ORDINARY_STRENGTH[card.rank])


def team_for_player(player: int) -> int:
    """Players 0 and 2 are Team A; players 1 and 3 are Team B."""
    if player not in range(4):
        raise ValueError("Player index must be 0, 1, 2, or 3")
    return player % 2


@dataclass(frozen=True)
class TrickResult:
    number: int
    plays: tuple[tuple[int, Card], ...]
    winner: int
    points: int


class RoundState:
    """State and rules for one eight-trick deal."""

    def __init__(
        self,
        round_number: int,
        hands: Sequence[Sequence[Card]],
        trump_suit: Suit,
        leader: int,
        jack_of_clubs_owner: int,
    ) -> None:
        if len(hands) != 4:
            raise ValueError("Belka requires exactly four hands")
        if any(len(hand) != 8 for hand in hands):
            raise ValueError("Each player must start with exactly eight cards")
        if leader not in range(4) or jack_of_clubs_owner not in range(4):
            raise ValueError("Leader and Jack of Clubs owner must be player indices 0-3")

        self.round_number = round_number
        self.hands: list[list[Card]] = [sorted(list(hand), key=Card.sort_key) for hand in hands]
        self.trump_suit = trump_suit
        self.leader = leader
        self.jack_of_clubs_owner = jack_of_clubs_owner
        self.current_trick: list[tuple[int, Card]] = []
        self.completed_tricks = 0
        self.team_points = [0, 0]
        self.tricks_won = [0, 0]
        self.last_trick: Optional[TrickResult] = None

    @property
    def is_complete(self) -> bool:
        return self.completed_tricks == 8

    @property
    def next_player(self) -> int:
        if self.is_complete:
            raise RuntimeError("This round is already complete")
        return (self.leader + len(self.current_trick)) % 4

    def hand_for(self, player: int) -> list[Card]:
        return list(self.hands[player])

    def legal_cards(self, player: Optional[int] = None) -> list[Card]:
        """Return cards the player is allowed to play at this moment.

        When a non-trump suit is led, a player must follow that suit if they
        have a non-Jack card of it. When trump is led, they must play a trump
        if they have one. Otherwise, any card is legal.
        """
        if self.is_complete:
            return []
        if player is None:
            player = self.next_player
        if player != self.next_player:
            raise ValueError(f"It is player {self.next_player + 1}'s turn, not player {player + 1}'s")

        hand = self.hands[player]
        if not self.current_trick:
            return list(hand)

        lead_card = self.current_trick[0][1]
        if is_trump(lead_card, self.trump_suit):
            available_trumps = [card for card in hand if is_trump(card, self.trump_suit)]
            return available_trumps if available_trumps else list(hand)

        cards_of_led_suit = [
            card for card in hand
            if card.suit == lead_card.suit and card.rank != Rank.JACK
        ]
        return cards_of_led_suit if cards_of_led_suit else list(hand)

    def play_card(self, player: int, card: Card) -> Optional[TrickResult]:
        """Play one card. Return a TrickResult when the four-card trick ends."""
        if self.is_complete:
            raise RuntimeError("This round is already complete")
        if player != self.next_player:
            raise ValueError(f"It is player {self.next_player + 1}'s turn")
        legal = self.legal_cards(player)
        if card not in legal:
            raise ValueError(f"Illegal move: {card}. Legal cards: {', '.join(map(str, legal))}")

        self.hands[player].remove(card)
        self.current_trick.append((player, card))

        if len(self.current_trick) < 4:
            return None

        plays = tuple(self.current_trick)
        winner = self._find_trick_winner(plays)
        points = sum(played_card.points for _, played_card in plays)
        winning_team = team_for_player(winner)
        self.team_points[winning_team] += points
        self.tricks_won[winning_team] += 1
        self.completed_tricks += 1

        result = TrickResult(
            number=self.completed_tricks,
            plays=plays,
            winner=winner,
            points=points,
        )
        self.last_trick = result
        self.current_trick = []
        self.leader = winner
        return result

    def _find_trick_winner(self, plays: Sequence[tuple[int, Card]]) -> int:
        lead_card = plays[0][1]
        trump_plays = [
            (player, card) for player, card in plays
            if is_trump(card, self.trump_suit)
        ]

        if trump_plays:
            return max(trump_plays, key=lambda item: trump_strength(item[1]))[0]

        suit_plays = [
            (player, card) for player, card in plays
            if card.suit == lead_card.suit and card.rank != Rank.JACK
        ]
        return max(suit_plays, key=lambda item: ORDINARY_STRENGTH[item[1].rank])[0]


@dataclass(frozen=True)
class RoundSummary:
    round_number: int
    points: tuple[int, int]
    tricks: tuple[int, int]
    winner_team: Optional[int]
    base_eyes: int
    jack_bonus: int
    carried_eyes: int
    eyes_awarded: int
    rollover_added: int
    naked_win: bool
    game_winner: Optional[int]


class BelkaGame:
    """Whole match: deals, trump selection, eyes, and win condition."""

    def __init__(
        self,
        target_eyes: int = 12,
        seat_trump_suits: Sequence[Suit] = (
            Suit.CLUBS, Suit.SPADES, Suit.HEARTS, Suit.DIAMONDS
        ),
        first_leader: int = 0,
        seed: Optional[int] = None,
    ) -> None:
        if target_eyes not in (6, 8, 12):
            raise ValueError("The target must be 6, 8, or 12 eyes")
        if len(seat_trump_suits) != 4 or set(seat_trump_suits) != set(Suit):
            raise ValueError("seat_trump_suits must contain each suit exactly once")
        if first_leader not in range(4):
            raise ValueError("first_leader must be 0, 1, 2, or 3")

        self.target_eyes = target_eyes
        self.seat_trump_suits = tuple(seat_trump_suits)
        self.first_leader = first_leader
        # Seeded RNG is useful for reproducible tests; live games use the
        # operating system random source so card order is harder to predict.
        self.rng = random.SystemRandom() if seed is None else random.Random(seed)
        self.round_number = 0
        self.eyes = [0, 0]
        self.rollover_eyes = 0
        self.current_round: Optional[RoundState] = None
        self._round_scored = True
        self.game_winner: Optional[int] = None

    def start_round(self) -> RoundState:
        if self.game_winner is not None:
            raise RuntimeError("The match is already over")
        if self.current_round is not None and not self.current_round.is_complete:
            raise RuntimeError("The current round has not finished")
        if not self._round_scored:
            raise RuntimeError("Call finish_round() before starting another round")

        self.round_number += 1
        deck = make_deck()
        self.rng.shuffle(deck)
        hands = [deck[i * 8:(i + 1) * 8] for i in range(4)]

        jack_of_clubs = Card(Rank.JACK, Suit.CLUBS)
        jack_owner = next(i for i, hand in enumerate(hands) if jack_of_clubs in hand)

        if self.round_number == 1:
            trump_suit = Suit.CLUBS
        else:
            # Assumption to confirm against local/house rules: each seat maps
            # to one suit, and the holder of J♣ determines trump by their seat.
            trump_suit = self.seat_trump_suits[jack_owner]

        # The rules page does not specify who opens a new deal; use the
        # configured first_leader for each deal until this is confirmed.
        leader = self.first_leader
        self.current_round = RoundState(
            round_number=self.round_number,
            hands=hands,
            trump_suit=trump_suit,
            leader=leader,
            jack_of_clubs_owner=jack_owner,
        )
        self._round_scored = False
        return self.current_round

    def finish_round(self) -> RoundSummary:
        state = self.current_round
        if state is None or not state.is_complete:
            raise RuntimeError("The current round must finish all eight tricks first")
        if self._round_scored:
            raise RuntimeError("This round has already been scored")

        points = tuple(state.team_points)
        tricks = tuple(state.tricks_won)
        naked_win = any(points[t] == 120 and tricks[t] == 8 for t in (0, 1))

        if points[0] == points[1]:
            # A 60-60 deal creates four eyes for the next team to win a deal.
            self.rollover_eyes += 4
            summary = RoundSummary(
                round_number=self.round_number,
                points=points,
                tricks=tricks,
                winner_team=None,
                base_eyes=0,
                jack_bonus=0,
                carried_eyes=0,
                eyes_awarded=0,
                rollover_added=4,
                naked_win=False,
                game_winner=None,
            )
        else:
            winner = 0 if points[0] > points[1] else 1
            winning_points = points[winner]
            base_eyes = 2 if self.round_number == 1 else (1 if winning_points <= 90 else 2)
            jack_owner_team = team_for_player(state.jack_of_clubs_owner)
            jack_bonus = 1 if self.round_number >= 2 and jack_owner_team != winner else 0
            carried = self.rollover_eyes
            awarded = base_eyes + jack_bonus + carried
            self.rollover_eyes = 0
            self.eyes[winner] += awarded

            if naked_win or self.eyes[winner] >= self.target_eyes:
                self.game_winner = winner

            summary = RoundSummary(
                round_number=self.round_number,
                points=points,
                tricks=tricks,
                winner_team=winner,
                base_eyes=base_eyes,
                jack_bonus=jack_bonus,
                carried_eyes=carried,
                eyes_awarded=awarded,
                rollover_added=0,
                naked_win=naked_win,
                game_winner=self.game_winner,
            )

        self._round_scored = True
        return summary


TEAM_NAMES = ("Team A (Players 1 & 3)", "Team B (Players 2 & 4)")


def _clear_screen() -> None:
    # ANSI clear works in modern macOS/Linux terminals and most modern Windows terminals.
    print("\033[2J\033[H", end="")


def _read_card_choice(hand: Sequence[Card], legal: Sequence[Card]) -> Card:
    legal_set = set(legal)
    while True:
        raw = input("Choose a card number (or q to quit): ").strip().lower()
        if raw in {"q", "quit", "exit"}:
            raise SystemExit("Game ended.")
        try:
            choice = int(raw)
        except ValueError:
            print("Please enter a number from the hand, or q to quit.")
            continue
        if not 1 <= choice <= len(hand):
            print(f"Choose a number between 1 and {len(hand)}.")
            continue
        card = hand[choice - 1]
        if card not in legal_set:
            print(f"{card} is not legal right now. Choose one marked with *.")
            continue
        return card


def play_local_game() -> None:
    print("Welcome to Белка (Belka)!\n")
    raw_target = input("Target eyes [6 / 8 / 12, default 12]: ").strip()
    target = int(raw_target) if raw_target else 12
    game = BelkaGame(target_eyes=target)

    print("\nTeams: Player 1 + Player 3 versus Player 2 + Player 4.")
    print("This is a pass-and-play version for four people sharing one computer.")
    input("Press Enter to start the first round...")

    while game.game_winner is None:
        state = game.start_round()
        print(f"\n--- Round {state.round_number} ---")
        print(f"Trump suit: {state.trump_suit.value}")
        print(f"Jack of Clubs is held by Player {state.jack_of_clubs_owner + 1}.")
        input("Press Enter to begin the round...")

        while not state.is_complete:
            player = state.next_player
            _clear_screen()
            print(f"BELKA — Round {state.round_number} / Trick {state.completed_tricks + 1} of 8")
            print(f"Trump: {state.trump_suit.value}    Eyes: A {game.eyes[0]} — B {game.eyes[1]}")
            print(f"Points this round: A {state.team_points[0]} — B {state.team_points[1]}")
            if state.current_trick:
                print("Cards already played: " + " | ".join(
                    f"P{p + 1}: {card}" for p, card in state.current_trick
                ))
            else:
                print("This player leads the trick.")

            input(f"\nPass the device to Player {player + 1}. Press Enter when ready...")
            _clear_screen()
            print(f"Player {player + 1}'s turn — Team {'A' if team_for_player(player) == 0 else 'B'}")
            hand = state.hand_for(player)
            legal = state.legal_cards(player)
            print("\nYour hand:")
            for i, card in enumerate(hand, start=1):
                marker = "*" if card in legal else " "
                print(f"  {i}. {str(card):>3} {marker}")
            print("\n* = legal move")
            card = _read_card_choice(hand, legal)
            result = state.play_card(player, card)

            if result is not None:
                _clear_screen()
                winner_team = team_for_player(result.winner)
                print(f"Trick {result.number}: Player {result.winner + 1} wins for Team {'A' if winner_team == 0 else 'B'}.")
                print(" | ".join(f"P{p + 1}: {played}" for p, played in result.plays))
                print(f"Trick points: {result.points}")
                print(f"Round points: Team A {state.team_points[0]} — Team B {state.team_points[1]}")
                input("Press Enter to continue...")

        summary = game.finish_round()
        print("\n========== ROUND RESULT ==========")
        print(f"Points: Team A {summary.points[0]} — Team B {summary.points[1]}")
        print(f"Tricks: Team A {summary.tricks[0]} — Team B {summary.tricks[1]}")
        if summary.winner_team is None:
            print("60–60! Four eyes are carried over to the next winning team.")
        else:
            winner_name = "A" if summary.winner_team == 0 else "B"
            print(f"Team {winner_name} wins the round.")
            print(f"Eyes: base {summary.base_eyes} + Jack of Clubs bonus {summary.jack_bonus} + carried {summary.carried_eyes} = {summary.eyes_awarded}")
            print(f"Match eyes: Team A {game.eyes[0]} — Team B {game.eyes[1]}")
            if summary.naked_win:
                print("Naked win: all eight tricks and all 120 points! The match ends immediately.")
        if game.game_winner is None:
            input("Press Enter for the next round...")

    print(f"\n🏆 {TEAM_NAMES[game.game_winner]} wins the match!")


if __name__ == "__main__":
    try:
        play_local_game()
    except (ValueError, KeyboardInterrupt) as exc:
        print(f"\nGame stopped: {exc}", file=sys.stderr)
