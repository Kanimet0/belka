# Belka — starter project

A small, dependency-free Python implementation of the core rules of **Белка**.
The first version is a local four-player, pass-and-play terminal game.

## Requirements

- Python 3.10 or newer
- No external Python packages

## Run the game

Open a terminal in this folder and run:

```bash
python belka.py
```

Choose a match target of 6, 8, or 12 eyes. Players take turns using one computer.
The program only shows the current player's hand after they take the device.

## Run the tests

```bash
python -m unittest discover -s tests -v
```

## What is implemented

- 32-card deck: 7, 8, 9, 10, J, Q, K, A in four suits
- Shuffling and dealing eight cards to each of four players (OS randomness in normal play; seeded shuffles for reproducible tests)
- Two teams: players 1 + 3 and players 2 + 4
- All four Jacks are trumps, ordered J♣ > J♠ > J♥ > J♦
- The selected trump suit is also trump
- Mandatory following of the led suit / trump when possible
- Trick winner, card points, round points, and trick counts
- Eyes, Jack of Clubs bonus, 60–60 rollover, match target, and naked win
- A local terminal interface for four human players

## Rule assumptions to confirm

The rules page at https://oynagames.kz/rules/belka describes the core game, but
some details are not fully specified in the text. They are isolated in the code
so they can be changed after checking the version you play:

1. **Seat-to-suit mapping:** after the first deal, the player holding J♣
   determines trump according to their seat. The default mapping is Player 1 →
   Clubs, Player 2 → Spades, Player 3 → Hearts, Player 4 → Diamonds. Change
   `seat_trump_suits` in `BelkaGame` if your table uses a different mapping.
2. **First leader:** Player 1 leads the first trick by default. Change
   `first_leader` in `BelkaGame` if another player should lead.
3. **Following a non-trump suit:** Jacks are treated as trumps, not as ordinary
   cards of their printed suit. Thus, a player with only the Jack of the led
   suit is considered unable to follow that suit.
4. **60–60:** each tied deal adds four eyes to a carry-over pot, awarded to the
   next deal's winner.

These are implementation choices, not claims that every local version of
Belka uses exactly these conventions.

## Project structure

```text
belka_starter/
├── belka.py           # rules engine + local terminal interface
├── README.md
└── tests/
    └── test_engine.py
```

## Planned next steps

1. Confirm the rule assumptions with your preferred version of Belka.
2. Add deterministic replay and more edge-case tests.
3. Add simple bots that choose only legal moves.
4. Build a browser interface and expose the game engine through a server API.
5. Add online rooms and stronger AI agents.
