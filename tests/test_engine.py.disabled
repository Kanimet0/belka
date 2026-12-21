import unittest

from belka import (
    BelkaGame,
    Card,
    Rank,
    RoundState,
    Suit,
    is_trump,
    make_deck,
)


class DeckTests(unittest.TestCase):
    def test_deck_has_32_unique_cards_and_120_points(self):
        deck = make_deck()
        self.assertEqual(len(deck), 32)
        self.assertEqual(len(set(deck)), 32)
        self.assertEqual(sum(card.points for card in deck), 120)
        self.assertEqual({card.rank for card in deck}, set(Rank))


class TrickRulesTests(unittest.TestCase):
    def make_state(self):
        # Eight cards per player, deliberately arranged for a follow-suit test.
        hands = [
            [Card(Rank.ACE, Suit.HEARTS), Card(Rank.SEVEN, Suit.CLUBS),
             Card(Rank.EIGHT, Suit.CLUBS), Card(Rank.NINE, Suit.CLUBS),
             Card(Rank.TEN, Suit.CLUBS), Card(Rank.QUEEN, Suit.CLUBS),
             Card(Rank.KING, Suit.CLUBS), Card(Rank.JACK, Suit.CLUBS)],
            [Card(Rank.SEVEN, Suit.HEARTS), Card(Rank.JACK, Suit.DIAMONDS),
             Card(Rank.EIGHT, Suit.SPADES), Card(Rank.NINE, Suit.SPADES),
             Card(Rank.TEN, Suit.SPADES), Card(Rank.QUEEN, Suit.SPADES),
             Card(Rank.KING, Suit.SPADES), Card(Rank.ACE, Suit.SPADES)],
            [Card(Rank.SEVEN, Suit.DIAMONDS), Card(Rank.EIGHT, Suit.DIAMONDS),
             Card(Rank.NINE, Suit.DIAMONDS), Card(Rank.TEN, Suit.DIAMONDS),
             Card(Rank.QUEEN, Suit.DIAMONDS), Card(Rank.KING, Suit.DIAMONDS),
             Card(Rank.ACE, Suit.DIAMONDS), Card(Rank.JACK, Suit.HEARTS)],
            [Card(Rank.SEVEN, Suit.SPADES), Card(Rank.EIGHT, Suit.HEARTS),
             Card(Rank.NINE, Suit.HEARTS), Card(Rank.TEN, Suit.HEARTS),
             Card(Rank.QUEEN, Suit.HEARTS), Card(Rank.KING, Suit.HEARTS),
             Card(Rank.ACE, Suit.HEARTS), Card(Rank.JACK, Suit.SPADES)],
        ]
        return RoundState(1, hands, Suit.CLUBS, 0, 0)

    def test_all_jacks_are_trumps(self):
        for suit in Suit:
            self.assertTrue(is_trump(Card(Rank.JACK, suit), Suit.CLUBS))

    def test_follow_suit_is_mandatory_when_available(self):
        state = self.make_state()
        state.current_trick = [(0, Card(Rank.ACE, Suit.HEARTS))]
        legal = state.legal_cards(1)
        self.assertEqual(legal, [Card(Rank.SEVEN, Suit.HEARTS)])

    def test_must_follow_trump_when_trump_is_led(self):
        state = self.make_state()
        state.current_trick = [(0, Card(Rank.SEVEN, Suit.CLUBS))]
        legal = state.legal_cards(1)
        self.assertIn(Card(Rank.JACK, Suit.DIAMONDS), legal)
        self.assertNotIn(Card(Rank.SEVEN, Suit.HEARTS), legal)

    def test_jack_of_clubs_beats_other_jacks(self):
        state = self.make_state()
        plays = [
            (0, Card(Rank.JACK, Suit.DIAMONDS)),
            (1, Card(Rank.JACK, Suit.HEARTS)),
            (2, Card(Rank.JACK, Suit.SPADES)),
            (3, Card(Rank.JACK, Suit.CLUBS)),
        ]
        self.assertEqual(state._find_trick_winner(plays), 3)


class ScoringTests(unittest.TestCase):
    def completed_game_with_score(self, round_number, points, jack_owner):
        game = BelkaGame(target_eyes=12, seed=4)
        # Create one actual round, then set its completed-round totals for an
        # isolated scoring test. This avoids encoding arbitrary card sequences.
        state = game.start_round()
        game.round_number = round_number
        state.round_number = round_number
        state.completed_tricks = 8
        state.team_points = list(points)
        state.tricks_won = [4, 4]
        state.jack_of_clubs_owner = jack_owner
        return game

    def test_first_round_winner_gets_two_eyes(self):
        game = self.completed_game_with_score(1, (70, 50), 0)
        summary = game.finish_round()
        self.assertEqual(summary.eyes_awarded, 2)
        self.assertEqual(game.eyes, [2, 0])

    def test_losing_team_holding_club_jack_gives_extra_eye_after_first_round(self):
        game = self.completed_game_with_score(2, (80, 40), 1)
        summary = game.finish_round()
        self.assertEqual(summary.base_eyes, 1)
        self.assertEqual(summary.jack_bonus, 1)
        self.assertEqual(summary.eyes_awarded, 2)

    def test_tie_carries_four_eyes(self):
        game = self.completed_game_with_score(2, (60, 60), 0)
        summary = game.finish_round()
        self.assertIsNone(summary.winner_team)
        self.assertEqual(game.rollover_eyes, 4)


if __name__ == "__main__":
    unittest.main()
