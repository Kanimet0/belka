import unittest

from belka_engine import (
    BelkaGame, Card, IllegalMove, Rank, RoundState, Suit,
    assign_seat_suits, is_trump, make_deck, team_for_seat,
)


class DeckTests(unittest.TestCase):
    def test_deck_has_32_unique_cards_and_120_points(self):
        deck = make_deck()
        self.assertEqual(len(deck), 32)
        self.assertEqual(len(set(deck)), 32)
        self.assertEqual(sum(card.points for card in deck), 120)

    def test_card_ids_are_stable(self):
        card = Card(Rank.ACE, Suit.HEARTS)
        self.assertEqual(card.id, "ACE_HEARTS")
        self.assertEqual(card.to_dict()["suit"], "♥")


class MappingTests(unittest.TestCase):
    def test_mapping_for_every_possible_jack_owner(self):
        for owner in range(4):
            mapping = assign_seat_suits(owner)
            self.assertEqual(mapping[owner], Suit.CLUBS)
            self.assertEqual(mapping[(owner + 2) % 4], Suit.SPADES)
            self.assertEqual(mapping[(owner + 1) % 4], Suit.HEARTS)
            self.assertEqual(mapping[(owner + 3) % 4], Suit.DIAMONDS)
            self.assertEqual(set(mapping.values()), set(Suit))

    def test_teams_are_across(self):
        self.assertEqual([team_for_seat(i) for i in range(4)], [0, 1, 0, 1])


class TrickRulesTests(unittest.TestCase):
    def make_state(self):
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

    def test_must_follow_led_nontrump_suit_when_possible(self):
        state = self.make_state()
        state.current_trick = [type("P", (), {"seat": 0, "card": Card(Rank.ACE, Suit.HEARTS)})()]
        legal = state.legal_cards(1)
        self.assertEqual(legal, [Card(Rank.SEVEN, Suit.HEARTS)])

    def test_must_follow_trump_when_trump_is_led(self):
        state = self.make_state()
        state.current_trick = [type("P", (), {"seat": 0, "card": Card(Rank.SEVEN, Suit.CLUBS)})()]
        legal = state.legal_cards(1)
        self.assertIn(Card(Rank.JACK, Suit.DIAMONDS), legal)
        self.assertNotIn(Card(Rank.SEVEN, Suit.HEARTS), legal)

    def test_jack_clubs_beats_other_jacks(self):
        state = self.make_state()
        from belka_engine import PlayedCard
        plays = [
            PlayedCard(0, Card(Rank.JACK, Suit.DIAMONDS)),
            PlayedCard(1, Card(Rank.JACK, Suit.HEARTS)),
            PlayedCard(2, Card(Rank.JACK, Suit.SPADES)),
            PlayedCard(3, Card(Rank.JACK, Suit.CLUBS)),
        ]
        self.assertEqual(state._find_trick_winner(plays), 3)

    def test_wrong_player_cannot_play(self):
        state = self.make_state()
        with self.assertRaises(IllegalMove):
            state.play_card(1, state.hands[1][0])


class MatchTests(unittest.TestCase):
    def completed_game(self, round_number, points, jack_owner, tricks=(4, 4)):
        game = BelkaGame(target_eyes=12, seed=7)
        state = game.start_round()
        game.round_number = round_number
        state.round_number = round_number
        state.completed_tricks = 8
        state.team_points = list(points)
        state.tricks_won = list(tricks)
        state.jack_clubs_owner = jack_owner
        return game

    def test_first_round_winner_gets_two_eyes(self):
        game = self.completed_game(1, (70, 50), 0)
        result = game.finish_round()
        self.assertEqual(result.eyes_awarded, 2)
        self.assertEqual(game.eyes, [2, 0])

    def test_second_round_61_to_90_points_get_one_eye(self):
        game = self.completed_game(2, (80, 40), 0)
        result = game.finish_round()
        self.assertEqual(result.base_eyes, 1)

    def test_second_round_91_or_more_points_get_two_eyes(self):
        game = self.completed_game(2, (96, 24), 0)
        result = game.finish_round()
        self.assertEqual(result.base_eyes, 2)

    def test_jack_clubs_with_losing_team_gives_one_bonus_eye(self):
        game = self.completed_game(2, (80, 40), 1)
        result = game.finish_round()
        self.assertEqual(result.jack_bonus, 1)
        self.assertEqual(result.eyes_awarded, 2)

    def test_ties_carry_two_eyes_not_four(self):
        game = self.completed_game(2, (60, 60), 0)
        first_tie = game.finish_round()
        self.assertIsNone(first_tie.winner_team)
        self.assertEqual(game.rollover_eyes, 2)

        state = game.start_round()
        state.completed_tricks = 8
        state.team_points = [60, 60]
        state.tricks_won = [4, 4]
        second_tie = game.finish_round()
        self.assertEqual(second_tie.eyes_awarded, 0)
        self.assertEqual(game.rollover_eyes, 2)

    def test_rollover_is_awarded_to_next_winner(self):
        game = self.completed_game(2, (60, 60), 0)
        game.finish_round()
        state = game.start_round()
        state.completed_tricks = 8
        state.team_points = [70, 50]
        state.jack_clubs_owner = 0  # J♣ is with the winning team, so no bonus eye.
        state.tricks_won = [5, 3]
        result = game.finish_round()
        self.assertEqual(result.rollover_eyes_used, 2)
        self.assertEqual(result.eyes_awarded, 3)  # 1 base + 2 carried


if __name__ == "__main__":
    unittest.main()
