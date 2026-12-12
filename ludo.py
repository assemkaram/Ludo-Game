"""
Ludo game implemented with Python and tkinter.

The game logic (Dice, Board, Piece, Player, ComputerPlayer, GameRules, LudoGame)
is independent of tkinter. Only LudoGUI handles rendering and user input.

Rules:
    - 2 to 4 players, with a configurable number of computer-controlled players.
    - A piece leaves its yard only on a roll of 6.
    - Colored start cells and star cells are safe; pieces on them cannot be captured.
    - Two pieces of the same color on one cell form a wall and cannot be captured.
    - An extra turn is granted for rolling a 6, capturing a piece, or reaching the finish.
    - Three consecutive 6s forfeit the turn.
    - Reaching the finish requires the exact number of remaining steps.

Usage: python ludo.py
"""
import math
import random
import tkinter as tk
from tkinter import simpledialog

IN_YARD = -1
LAST_PATH_STEP = 50
LAST = 56


class Dice:
    """A six-sided die."""

    def __init__(self):
        self.value = 0

    def roll(self):
        """Rolls the die and returns a value from 1 to 6."""
        self.value = random.randint(1, 6)
        return self.value

    def get_value(self):
        """Returns the most recent roll."""
        return self.value


class Board:
    """Static board layout: main track, colored lanes, yards, and safe cells."""

    PATH = (
        [(6, c) for c in range(1, 6)] + [(r, 6) for r in range(5, -1, -1)]
        + [(0, 7), (0, 8)]
        + [(r, 8) for r in range(1, 6)] + [(6, c) for c in range(9, 15)]
        + [(7, 14), (8, 14)]
        + [(8, c) for c in range(13, 8, -1)] + [(r, 8) for r in range(9, 15)]
        + [(14, 7), (14, 6)]
        + [(r, 6) for r in range(13, 8, -1)] + [(8, c) for c in range(5, -1, -1)]
        + [(7, 0), (6, 0)]
    )
    START = [0, 13, 26, 39]
    SAFE = {0, 13, 26, 39, 8, 21, 34, 47}
    HOME_COL = [
        [(7, c) for c in range(1, 6)],
        [(r, 7) for r in range(1, 6)],
        [(7, c) for c in range(13, 8, -1)],
        [(r, 7) for r in range(13, 8, -1)],
    ]
    YARD = [(0, 0), (0, 9), (9, 9), (9, 0)]
    YARD_SPOTS = [(1.5, 1.5), (1.5, 4.5), (4.5, 1.5), (4.5, 4.5)]
    FINISH = [(7.5, 6.7), (6.7, 7.5), (7.5, 8.3), (8.3, 7.5)]

    def absolute_cell(self, color, progress):
        """Returns the main-track index (0 to 51) for a piece's color and progress."""
        return (self.START[color] + progress) % 52

    def is_safe_cell(self, cell):
        """Returns True if pieces on the cell cannot be captured."""
        return cell in self.SAFE

    def get_position(self, piece):
        """Returns the piece's on-screen (row, column) position in cell units."""
        color, prog = piece.color, piece.progress

        if prog == IN_YARD:
            r0, c0 = self.YARD[color]
            dr, dc = self.YARD_SPOTS[piece.index]
            return r0 + dr, c0 + dc

        if prog <= LAST_PATH_STEP:
            r, c = self.PATH[self.absolute_cell(color, prog)]
            return r + 0.5, c + 0.5

        if prog < LAST:
            r, c = self.HOME_COL[color][prog - 51]
            return r + 0.5, c + 0.5

        return self.FINISH[color]


class Piece:
    """A single piece tracking its progress along its route."""

    def __init__(self, color, index):
        self.color = color
        self.index = index
        self.progress = IN_YARD

    @property
    def is_home(self):
        return self.progress == IN_YARD

    @property
    def is_finished(self):
        return self.progress == LAST

    @property
    def on_main_path(self):
        return 0 <= self.progress <= LAST_PATH_STEP

    def move(self, steps):
        """Moves the piece by the given steps, or brings it out of the yard."""
        self.progress = 0 if self.is_home else self.progress + steps

    def step_forward(self):
        """Advances the piece by exactly one step, used for animation."""
        self.progress += 1

    def send_home(self):
        """Returns the piece to its yard."""
        self.progress = IN_YARD

    def get_position(self, board):
        """Returns the main-track cell index, or None if not on the main track."""
        if self.on_main_path:
            return board.absolute_cell(self.color, self.progress)
        return None


class Player:
    """A human-controlled player with a color, a name, and four pieces."""

    is_computer = False

    def __init__(self, color, name):
        self.color = color
        self.name = name
        self.pieces = [Piece(color, i) for i in range(4)]

    def has_won(self):
        return all(p.is_finished for p in self.pieces)

    def pieces_on_cell(self, board, cell):
        """Returns this player's pieces located on the given main-track cell."""
        return [p for p in self.pieces if p.get_position(board) == cell]


class ComputerPlayer(Player):
    """A computer-controlled player that selects moves with a simple scoring system."""

    is_computer = True

    def choose_piece(self, options, steps, rules, opponents):
        """Returns the highest-scoring piece among the legal options.

        Scoring favors reaching the finish, leaving the yard, capturing,
        and landing on a safe cell, with progress as a baseline.
        """
        best, best_score = options[0], -1
        for piece in options:
            new = rules.target_progress(piece, steps)
            score = new

            if new == LAST:
                score += 100
            if piece.is_home:
                score += 40
            if rules.would_capture(piece, steps, opponents):
                score += 80
            elif new <= LAST_PATH_STEP and rules.board.is_safe_cell(
                    rules.board.absolute_cell(piece.color, new)):
                score += 15

            if score > best_score:
                best, best_score = piece, score
        return best


class GameRules:
    """Movement, capture, win, and extra-turn rules."""

    def __init__(self, board):
        self.board = board

    def can_leave_home(self, steps):
        return steps == 6

    def can_move(self, piece, steps):
        if piece.is_home:
            return self.can_leave_home(steps)
        return piece.progress + steps <= LAST

    def movable_pieces(self, player, steps):
        return [p for p in player.pieces if self.can_move(p, steps)]

    def target_progress(self, piece, steps):
        """Returns the piece's progress after a move, without applying it."""
        return 0 if piece.is_home else piece.progress + steps

    def _victims(self, opponent, cell):
        """Returns the opponent's capturable pieces on a cell (none if they form a wall)."""
        here = opponent.pieces_on_cell(self.board, cell)
        return here if len(here) == 1 else []

    def would_capture(self, piece, steps, opponents):
        """Returns True if the move would capture an opponent's piece."""
        new = self.target_progress(piece, steps)
        if new > LAST_PATH_STEP:
            return False
        cell = self.board.absolute_cell(piece.color, new)
        if self.board.is_safe_cell(cell):
            return False
        return any(self._victims(opp, cell) for opp in opponents)

    def check_capture(self, piece, opponents):
        """Returns the opponent pieces captured by the piece's current position."""
        cell = piece.get_position(self.board)
        if cell is None or self.board.is_safe_cell(cell):
            return []
        captured = []
        for opp in opponents:
            captured += self._victims(opp, cell)
        return captured

    def check_win(self, player):
        return player.has_won()

    def check_extra_turn(self, steps, captured, piece):
        """Returns True if a 6 was rolled, a capture occurred, or a piece finished."""
        return steps == 6 or bool(captured) or piece.is_finished


class LudoGame:
    """Game flow without rendering: turns, dice, and win state."""

    COLORS_BY_COUNT = {2: [0, 2], 3: [0, 1, 2], 4: [0, 1, 2, 3]}
    NAMES = ["Red", "Green", "Yellow", "Blue"]

    def __init__(self, total, computers):
        """
        Args:
            total: Total number of players (2 to 4).
            computers: Number of computer-controlled players.
        """
        self.board = Board()
        self.dice = Dice()
        self.rules = GameRules(self.board)
        humans = total - computers
        self.players = []
        for k, color in enumerate(self.COLORS_BY_COUNT[total]):
            cls = Player if k < humans else ComputerPlayer
            self.players.append(cls(color, self.NAMES[color]))
        self.start_game()

    def start_game(self):
        self.current = 0
        self.sixes = 0
        self.options = []
        self.lost_turn = False
        self.game_over = False
        self.winner = None

    @property
    def current_player(self):
        return self.players[self.current]

    def opponents(self):
        return [p for p in self.players if p is not self.current_player]

    def roll_dice(self):
        """Rolls the dice, computes movable pieces, and applies the three-6s rule."""
        value = self.dice.roll()
        self.sixes = self.sixes + 1 if value == 6 else 0
        self.lost_turn = self.sixes == 3
        self.options = [] if self.lost_turn else \
            self.rules.movable_pieces(self.current_player, value)
        return value

    def finish_move(self, piece):
        """Resolves captures and win state after a move.

        Returns:
            True if the current player earns an extra turn.
        """
        captured = self.rules.check_capture(piece, self.opponents())
        for victim in captured:
            victim.send_home()
        self.options = []

        if self.rules.check_win(self.current_player):
            self.game_over = True
            self.winner = self.current_player
            return False
        return self.rules.check_extra_turn(self.dice.value, captured, piece)

    def next_turn(self):
        self.sixes = 0
        self.current = (self.current + 1) % len(self.players)

    def check_winner(self):
        return self.winner


CELL = 44
COLORS = ["#e53935", "#43a047", "#fdd835", "#1e88e5"]
LIGHT = ["#ffcdd2", "#c8e6c9", "#fff9c4", "#bbdefb"]


class LudoGUI:
    """Rendering, input handling, and animation."""

    def __init__(self, root, game):
        """
        Args:
            root: The main tk.Tk window.
            game: The LudoGame instance.
        """
        self.root = root
        self.game = game
        self.board = game.board
        self.waiting = False
        root.title("Ludo")

        self.canvas = tk.Canvas(root, width=15 * CELL, height=15 * CELL,
                                bg="white", highlightthickness=0)
        self.canvas.pack()

        self.info = tk.Label(root, font=("Arial", 14), pady=6)
        self.info.pack()

        self.btn = tk.Button(root, text="Roll dice 🎲", font=("Arial", 14),
                             command=self.on_roll)
        self.btn.pack(pady=6)

        self.canvas.bind("<Button-1>", self.on_click)
        self.draw()
        self.start_turn()

    def draw_cell(self, r, c, fill):
        self.canvas.create_rectangle(c * CELL, r * CELL, (c + 1) * CELL,
                                     (r + 1) * CELL, fill=fill, outline="#555")

    def draw(self):
        """Redraws the full board and all pieces."""
        cv, b = self.canvas, self.board
        active = [p.color for p in self.game.players]
        cv.delete("all")

        for color in range(4):
            r0, c0 = b.YARD[color]
            on = color in active
            cv.create_rectangle(c0 * CELL, r0 * CELL, (c0 + 6) * CELL, (r0 + 6) * CELL,
                                fill=COLORS[color] if on else "#bdbdbd",
                                outline="#333", width=2)
            cv.create_rectangle((c0 + 1) * CELL, (r0 + 1) * CELL, (c0 + 5) * CELL,
                                (r0 + 5) * CELL, fill=LIGHT[color] if on else "#eeeeee",
                                outline="")
            for dr, dc in (b.YARD_SPOTS if on else []):
                x, y = (c0 + dc) * CELL, (r0 + dr) * CELL
                cv.create_oval(x - 17, y - 17, x + 17, y + 17, fill="white", outline="#888")

        for idx, (r, c) in enumerate(b.PATH):
            fill = COLORS[b.START.index(idx)] if idx in b.START else "white"
            self.draw_cell(r, c, fill)
            if idx in b.SAFE and idx not in b.START:
                cv.create_text((c + .5) * CELL, (r + .5) * CELL, text="★",
                               font=("Arial", 16), fill="#777")

        for color in range(4):
            for r, c in b.HOME_COL[color]:
                self.draw_cell(r, c, COLORS[color])

        tri = [([6, 6, 6, 9, 7.5, 7.5], 0), ([6, 6, 9, 6, 7.5, 7.5], 1),
               ([9, 6, 9, 9, 7.5, 7.5], 2), ([6, 9, 9, 9, 7.5, 7.5], 3)]
        for pts, color in tri:
            cv.create_polygon([v * CELL for v in pts], fill=COLORS[color], outline="#333")

        self.draw_pieces()

    def draw_pieces(self):
        """Draws all pieces, offsetting those sharing a cell and highlighting movable ones."""
        groups = {}
        for player in self.game.players:
            for piece in player.pieces:
                r, c = self.board.get_position(piece)
                groups.setdefault((round(r, 1), round(c, 1)), []).append(piece)

        for (r, c), pieces in groups.items():
            for k, piece in enumerate(pieces):
                off = k - (len(pieces) - 1) / 2
                x, y = c * CELL + off * 9, r * CELL - off * 3
                movable = self.waiting and piece in self.game.options
                cv = self.canvas
                cv.create_oval(x - 15, y - 15, x + 15, y + 15, fill=COLORS[piece.color],
                               outline="magenta" if movable else "black",
                               width=4 if movable else 2)
                cv.create_oval(x - 6, y - 6, x + 6, y + 6, fill="white", outline="")

    def start_turn(self):
        """Starts the current player's turn. Computer rolls are triggered automatically."""
        player = self.game.current_player
        self.info.config(text=f"{player.name}'s turn",
                         fg="#b59b00" if player.color == 2 else COLORS[player.color])
        self.draw()
        if player.is_computer:
            self.btn.config(state="disabled")
            self.root.after(700, self.on_roll)
        else:
            self.btn.config(state="normal")

    def on_roll(self):
        """Handles a dice roll and selects the next action."""
        if self.waiting or self.game.game_over:
            return
        game, player = self.game, self.game.current_player
        self.btn.config(state="disabled")
        value = game.roll_dice()
        self.info.config(text=f"{player.name} rolled {value}")

        if game.lost_turn:
            self.info.config(text=f"{player.name} rolled three 6s - turn lost!")
            self.root.after(1200, self.next_turn)
        elif not game.options:
            self.root.after(900, self.next_turn)
        elif player.is_computer:
            piece = player.choose_piece(game.options, value, game.rules, game.opponents())
            self.root.after(800, lambda: self.move_piece(piece))
        else:
            self.waiting = True
            self.draw()

    def on_click(self, e):
        """Moves the clicked piece if it is one of the movable options."""
        if not self.waiting:
            return
        for piece in self.game.options:
            r, c = self.board.get_position(piece)
            if math.hypot(e.x - c * CELL, e.y - r * CELL) < CELL * 0.6:
                self.waiting = False
                self.move_piece(piece)
                return

    def move_piece(self, piece):
        """Starts moving a piece, animating it step by step."""
        self.game.options = []
        if piece.is_home:
            piece.move(1)
            self.draw()
            self.root.after(300, lambda: self.after_move(piece))
        else:
            self.walk(piece, piece.progress + self.game.dice.value)

    def walk(self, piece, target):
        """Advances the piece one step at a time until it reaches the target."""
        piece.step_forward()
        self.draw()
        if piece.progress < target:
            self.root.after(250, lambda: self.walk(piece, target))
        else:
            self.root.after(200, lambda: self.after_move(piece))

    def after_move(self, piece):
        """Resolves a completed move: captures, win state, and turn transition."""
        extra_turn = self.game.finish_move(piece)
        self.draw()
        if self.game.game_over:
            self.info.config(text=f"🏆 {self.game.winner.name} wins!")
            self.btn.config(state="disabled")
        elif extra_turn:
            self.root.after(500, self.start_turn)
        else:
            self.root.after(500, self.next_turn)

    def next_turn(self):
        self.game.next_turn()
        self.start_turn()


if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()

    total = simpledialog.askinteger("Ludo", "Total number of players (2-4):",
                                    minvalue=2, maxvalue=4, initialvalue=4, parent=root) or 4

    computers = simpledialog.askinteger(
        "Ludo", f"How many of them are computer? (0-{total - 1}):",
        minvalue=0, maxvalue=total - 1, initialvalue=total - 1, parent=root)
    if computers is None:
        computers = total - 1

    root.deiconify()
    LudoGUI(root, LudoGame(total, computers))
    root.mainloop()
