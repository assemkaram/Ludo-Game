"""
لعبة لودو (Ludo) بـ Python و tkinter - نسخة مقسّمة لكلاسات

الكلاسات (من الأبسط للأعقد):
  Dice            -> النرد
  Piece           -> حجر واحد (مكانه + حركته)
  Player          -> لاعب (اسمه + 4 أحجار)
  ComputerPlayer  -> لاعب كمبيوتر (يرث من Player ويختار الحجر لوحده)
  Board           -> اللوحة (المسار والخلايا الآمنة وإحداثيات الأحجار)
  GameRules       -> قواعد اللعبة (مين يتحرك؟ مين يتاكل؟ دور إضافي؟)
  LudoGame        -> منطق اللعبة كله (الأدوار والفوز) من غير أي رسم
  LudoGUI         -> الواجهة الرسومية (الرسم والضغط والأنيميشن)

مهم: كل الكلاسات ما عدا LudoGUI ما بتعرفش tkinter خالص،
يعني تقدري تفهمي المنطق لوحده من غير ما تفكري في الرسم.

القواعد:
- من 2 إلى 4 لاعبين وتختاري كام منهم كمبيوتر
- تحتاج 6 لإخراج الحجر من البيت
- الخلايا الملونة وخلايا النجمة ★ آمنة (مفيش أكل فيها)
- الحائط: حجرين من نفس اللون في خلية واحدة لا يمكن أكلهم
- دور إضافي: لو جبتي 6 أو أكلتي حجر أو وصّلتي حجر للنهاية
- ثلاث ستات ورا بعض = تخسري دورك
- الدخول للنهاية يحتاج الرقم الدقيق

التشغيل: python ludo.py
"""
import math
import random
import tkinter as tk
from tkinter import simpledialog

# التقدم (progress) لأي حجر:
#   -1       = لسه في البيت (القاعدة)
#   0..50    = على المسار الرئيسي (51 خطوة)
#   51..55   = في الممر الملون الأخير
#   56 (LAST)= وصل للنهاية
IN_YARD = -1
LAST_PATH_STEP = 50
LAST = 56


# ======================================================================
# 1) Dice - النرد
# ======================================================================
class Dice:
    def __init__(self):
        self.value = 0

    def roll(self):
        self.value = random.randint(1, 6)
        return self.value

    def get_value(self):
        return self.value


# ======================================================================
# 2) Board - اللوحة (بيانات ثابتة بس، مفيش رسم هنا)
# ======================================================================
class Board:
    # المسار الرئيسي: 52 خلية (صف، عمود) باتجاه عقارب الساعة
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
    # رقم الخلية اللي كل لون بيبدأ منها على المسار
    START = [0, 13, 26, 39]
    # الخلايا الآمنة: خلايا البداية + خلايا النجمة
    SAFE = {0, 13, 26, 39, 8, 21, 34, 47}
    # الممر الملون الأخير لكل لون (5 خلايا)
    HOME_COL = [
        [(7, c) for c in range(1, 6)],
        [(r, 7) for r in range(1, 6)],
        [(7, c) for c in range(13, 8, -1)],
        [(r, 7) for r in range(13, 8, -1)],
    ]
    # أماكن البيوت (القواعد) ومواضع الأحجار جواها
    YARD = [(0, 0), (0, 9), (9, 9), (9, 0)]
    YARD_SPOTS = [(1.5, 1.5), (1.5, 4.5), (4.5, 1.5), (4.5, 4.5)]
    # مكان الحجر لما يوصل للنهاية (في نص اللوحة)
    FINISH = [(7.5, 6.7), (6.7, 7.5), (7.5, 8.3), (8.3, 7.5)]

    def absolute_cell(self, color, progress):
        """رقم الخلية على المسار (0..51) لحجر لونه color وتقدمه progress."""
        return (self.START[color] + progress) % 52

    def is_safe_cell(self, cell):
        return cell in self.SAFE

    def get_position(self, piece):
        """مكان الحجر على الشاشة (صف، عمود) بوحدات الخلايا."""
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


# ======================================================================
# 3) Piece - حجر واحد
# ======================================================================
class Piece:
    def __init__(self, color, index):
        self.color = color          # 0=أحمر 1=أخضر 2=أصفر 3=أزرق
        self.index = index          # رقم الحجر (0..3) جوه لاعبه
        self.progress = IN_YARD

    @property
    def is_home(self):              # لسه في البيت؟
        return self.progress == IN_YARD

    @property
    def is_finished(self):
        return self.progress == LAST

    @property
    def on_main_path(self):         # على المسار الرئيسي (يعني ممكن يتاكل)؟
        return 0 <= self.progress <= LAST_PATH_STEP

    def move(self, steps):
        """يتحرك steps خطوة مرة واحدة (أو يخرج من البيت لو كان فيه)."""
        self.progress = 0 if self.is_home else self.progress + steps

    def step_forward(self):
        """خطوة واحدة بس (بنستخدمها في الأنيميشن)."""
        self.progress += 1

    def send_home(self):
        self.progress = IN_YARD

    def get_position(self, board):
        """رقم الخلية على المسار (أو None لو مش على المسار الرئيسي)."""
        if self.on_main_path:
            return board.absolute_cell(self.color, self.progress)
        return None


# ======================================================================
# 4) Player و ComputerPlayer
# ======================================================================
class Player:
    is_computer = False

    def __init__(self, color, name):
        self.color = color
        self.name = name
        self.pieces = [Piece(color, i) for i in range(4)]

    def has_won(self):
        return all(p.is_finished for p in self.pieces)

    def pieces_on_cell(self, board, cell):
        """أحجار اللاعب الواقفة على خلية معينة من المسار."""
        return [p for p in self.pieces if p.get_position(board) == cell]


class ComputerPlayer(Player):
    is_computer = True

    def choose_piece(self, options, steps, rules, opponents):
        """يختار أحسن حجر من options بنظام نقاط بسيط."""
        best, best_score = options[0], -1
        for piece in options:
            new = rules.target_progress(piece, steps)
            score = new                                  # الأبعد أحسن
            if new == LAST:
                score += 100                             # يوصل للنهاية
            if piece.is_home:
                score += 40                              # يخرج من البيت
            if rules.would_capture(piece, steps, opponents):
                score += 80                              # ياكل حجر
            elif new <= LAST_PATH_STEP and rules.board.is_safe_cell(
                    rules.board.absolute_cell(piece.color, new)):
                score += 15                              # يقف في مكان آمن
            if score > best_score:
                best, best_score = piece, score
        return best


# ======================================================================
# 5) GameRules - قواعد اللعبة
# ======================================================================
class GameRules:
    def __init__(self, board):
        self.board = board

    def can_leave_home(self, steps):
        return steps == 6

    def can_move(self, piece, steps):
        if piece.is_home:
            return self.can_leave_home(steps)
        return piece.progress + steps <= LAST            # الرقم الدقيق للنهاية

    def movable_pieces(self, player, steps):
        return [p for p in player.pieces if self.can_move(p, steps)]

    def target_progress(self, piece, steps):
        return 0 if piece.is_home else piece.progress + steps

    def _victims(self, opponent, cell):
        """أحجار الخصم اللي ممكن تتاكل في الخلية (الحائط = حجرين فأكثر = محميين)."""
        here = opponent.pieces_on_cell(self.board, cell)
        return here if len(here) == 1 else []

    def would_capture(self, piece, steps, opponents):
        """هل الحركة دي هتاكل حجر؟ (الكمبيوتر بيستخدمها قبل ما يتحرك)."""
        new = self.target_progress(piece, steps)
        if new > LAST_PATH_STEP:
            return False
        cell = self.board.absolute_cell(piece.color, new)
        if self.board.is_safe_cell(cell):
            return False
        return any(self._victims(opp, cell) for opp in opponents)

    def check_capture(self, piece, opponents):
        """بعد ما الحجر وقف: يرجّع أحجار الخصم اللي اتاكلت."""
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
        return steps == 6 or bool(captured) or piece.is_finished


# ======================================================================
# 6) LudoGame - منطق اللعبة (من غير رسم)
# ======================================================================
class LudoGame:
    # الألوان المشاركة: لاعبين = أحمر وأصفر (متقابلين)
    COLORS_BY_COUNT = {2: [0, 2], 3: [0, 1, 2], 4: [0, 1, 2, 3]}
    NAMES = ["Red", "Green", "Yellow", "Blue"]

    def __init__(self, total, computers):
        self.board = Board()
        self.dice = Dice()
        self.rules = GameRules(self.board)
        humans = total - computers
        self.players = []
        for k, color in enumerate(self.COLORS_BY_COUNT[total]):
            cls = Player if k < humans else ComputerPlayer   # البشر أولاً
            self.players.append(cls(color, self.NAMES[color]))
        self.start_game()

    def start_game(self):
        self.current = 0            # رقم اللاعب اللي عليه الدور
        self.sixes = 0              # عدد الستات المتتالية
        self.options = []           # الأحجار اللي ممكن تتحرك
        self.lost_turn = False
        self.game_over = False
        self.winner = None

    @property
    def current_player(self):
        return self.players[self.current]

    def opponents(self):
        return [p for p in self.players if p is not self.current_player]

    def roll_dice(self):
        """يرمي النرد ويحسب الأحجار المتاحة وقاعدة الثلاث ستات."""
        value = self.dice.roll()
        self.sixes = self.sixes + 1 if value == 6 else 0
        self.lost_turn = self.sixes == 3
        self.options = [] if self.lost_turn else \
            self.rules.movable_pieces(self.current_player, value)
        return value

    def finish_move(self, piece):
        """بعد ما الحجر يوصل مكانه: أكل؟ فوز؟ دور إضافي؟
        بترجع True لو اللاعب ياخد دور إضافي."""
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


# ======================================================================
# 7) LudoGUI - الواجهة الرسومية (الرسم + الضغط + الأنيميشن)
# ======================================================================
CELL = 44
COLORS = ["#e53935", "#43a047", "#fdd835", "#1e88e5"]
LIGHT = ["#ffcdd2", "#c8e6c9", "#fff9c4", "#bbdefb"]


class LudoGUI:
    def __init__(self, root, game):
        self.root = root
        self.game = game
        self.board = game.board
        self.waiting = False        # مستنيين البشري يختار حجر؟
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

    # ---------- الرسم ----------
    def draw_cell(self, r, c, fill):
        self.canvas.create_rectangle(c * CELL, r * CELL, (c + 1) * CELL,
                                     (r + 1) * CELL, fill=fill, outline="#555")

    def draw(self):
        cv, b = self.canvas, self.board
        active = [p.color for p in self.game.players]
        cv.delete("all")
        for color in range(4):                       # البيوت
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
        for idx, (r, c) in enumerate(b.PATH):        # المسار
            fill = COLORS[b.START.index(idx)] if idx in b.START else "white"
            self.draw_cell(r, c, fill)
            if idx in b.SAFE and idx not in b.START:
                cv.create_text((c + .5) * CELL, (r + .5) * CELL, text="★",
                               font=("Arial", 16), fill="#777")
        for color in range(4):                       # ممرات النهاية
            for r, c in b.HOME_COL[color]:
                self.draw_cell(r, c, COLORS[color])
        tri = [([6, 6, 6, 9, 7.5, 7.5], 0), ([6, 6, 9, 6, 7.5, 7.5], 1),
               ([9, 6, 9, 9, 7.5, 7.5], 2), ([6, 9, 9, 9, 7.5, 7.5], 3)]
        for pts, color in tri:                       # مثلثات المركز
            cv.create_polygon([v * CELL for v in pts], fill=COLORS[color], outline="#333")
        self.draw_pieces()

    def draw_pieces(self):
        groups = {}                                  # الأحجار اللي في نفس الخلية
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

    # ---------- سير الدور ----------
    def start_turn(self):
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
        if not self.waiting:
            return
        for piece in self.game.options:
            r, c = self.board.get_position(piece)
            if math.hypot(e.x - c * CELL, e.y - r * CELL) < CELL * 0.6:
                self.waiting = False
                self.move_piece(piece)
                return

    def move_piece(self, piece):
        """يحرك الحجر خطوة خطوة (1، 2، 3...) بدل ما يقفز مرة واحدة."""
        self.game.options = []
        if piece.is_home:                            # خروج من البيت
            piece.move(1)
            self.draw()
            self.root.after(300, lambda: self.after_move(piece))
        else:
            self.walk(piece, piece.progress + self.game.dice.value)

    def walk(self, piece, target):
        piece.step_forward()
        self.draw()
        if piece.progress < target:
            self.root.after(250, lambda: self.walk(piece, target))   # سرعة الخطوة
        else:
            self.root.after(200, lambda: self.after_move(piece))

    def after_move(self, piece):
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


# ======================================================================
# تشغيل اللعبة
# ======================================================================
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
