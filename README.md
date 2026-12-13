# Ludo (Python + tkinter)

A desktop implementation of the classic Ludo board game, written in Python with a `tkinter` GUI. You can play against friends on the same computer, against computer opponents, or watch a computer-only game.

## Features

- 2 to 4 players, with any number of them controlled by the computer
- Animated piece movement, step by step
- Clickable piece selection with highlighted legal moves
- Capturing, safe squares, and walls (two pieces of the same color block a square)
- Extra turns on a 6, a capture, or reaching the finish
- Three 6s in a row forfeits your turn
- Exact roll required to reach the finish

## Requirements

- Python 3.8 or newer
- `tkinter` (included with most Python installers. On Linux you may need `sudo apt install python3-tk`.)

No third-party packages are needed.

## Running the Game

```bash
python ludo.py
```

On startup you will be asked for:

1. **Total number of players** (2 to 4, default 4)
2. **How many of them are computer players** (default: all except one)

Player colors are assigned as follows:

| Players | Colors                            |
|---------|-----------------------------------|
| 2       | Red, Yellow (opposite each other) |
| 3       | Red, Green, Yellow                |
| 4       | Red, Green, Yellow, Blue          |

Human players always take the first seats, and computer players take the remaining ones.

## How to Play

1. Click **Roll dice 🎲** on your turn.
2. If you have a legal move, the movable pieces are outlined in magenta. Click one to move it.
3. If no move is legal, the turn passes automatically.

### Rules

- **Leaving the yard:** You need a **6** to bring a piece out of its home base.
- **Safe squares:** Your starting square and the star squares (★) are safe. Pieces cannot be captured there.
- **Capturing:** Landing on an opponent's lone piece sends it back to its yard.
- **Walls:** If two pieces of the same color share a square, neither can be captured, and opponents cannot pass through.
- **Extra turn:** You get another roll after rolling a 6, capturing a piece, or moving a piece into the finish.
- **Three 6s:** Rolling three 6s in a row costs you your turn.
- **Finishing:** A piece must land on the finish with an exact roll. All four pieces must finish to win.

> **Note on walls:** In the current code, a square holding two or more pieces of the same player is protected, so opponents cannot capture any of them there.

## Project Structure

Everything is in a single file, `ludo.py`, split into classes ordered from simplest to most complex:

| Class            | Responsibility                                                                     |
|------------------|------------------------------------------------------------------------------------|
| `Dice`           | Rolls a number from 1 to 6                                                         |
| `Piece`          | One piece: its color, index, and progress along its route                          |
| `Player`         | A human player with four pieces                                                    |
| `ComputerPlayer` | Inherits from `Player` and picks moves using a simple scoring system               |
| `Board`          | Static board data: the path, start and safe squares, home columns, and coordinates |
| `GameRules`      | Movement legality, captures, walls, and extra-turn checks                          |
| `LudoGame`       | Turn order, dice handling, win detection, and game state (no drawing)              |
| `LudoGUI`        | All `tkinter` drawing, input handling, and animation                               |

The game logic (everything except `LudoGUI`) does not import `tkinter`, so it can be read, tested, or reused independently of the interface.

### Progress Values

Each piece's `progress` value tracks where it is:

| Value     | Meaning                   |
|-----------|---------------------------|
| `-1`      | In the yard (home base)   |
| `0 – 50`  | On the main 51-step track |
| `51 – 55` | In the final colored lane |
| `56`      | Finished                  |

## Computer Player Strategy

The computer scores each legal move and picks the highest:

- Reaching the finish: +100
- Capturing a piece: +80
- Leaving the yard: +40
- Landing on a safe square: +15
- Otherwise, the further the piece moves, the higher the score

This is a simple heuristic, not a search-based AI.

## Known Limitations

- The computer does not consider threats from opponents when choosing moves.
- Players are not named; they are identified only by color.
- Moves are made by mouse only; there is no keyboard control.

## Team

1. Assem Karam
2. Seif Eldin Ahmed
3. Maria Atef
4. Merna Hany
5. Yousef Hussein
6. Amira Saad
7. Menna Gomma
