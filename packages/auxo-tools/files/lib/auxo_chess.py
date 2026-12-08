"""Chess for Auxo: the rules, and Axo as the opponent.

Pure Python, no other chess program needed (if Stockfish is installed, the "Grandmaster" level
uses it). Everything here is testable without a screen; bin/auxo-chess is the board.

  Position.start() / Position.from_fen(fen)
  pos.legal()                     every legal move: (from, to, promotion) with squares 0..63 (a1=0, h8=63)
  pos.play(move)                  the position after a move (positions don't change; this returns a new one)
  pos.san(move)                   "Nxe5+", "O-O", "e8=Q#"
  pos.status(history)             "play", "checkmate", "stalemate", "fifty", "repetition", "material"
  best_move(pos, level, history)  Axo's move: levels noob, beginner, elo500, medium, hard, expert, grandmaster
  axo_line(event, …)              what Axo says about a move
"""
import random
import shutil
import subprocess
import time

FILES = "abcdefgh"
START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
VALUE = {"P": 100, "N": 320, "B": 330, "R": 500, "Q": 900, "K": 0}
NAME = {"P": "pawn", "N": "knight", "B": "bishop", "R": "rook", "Q": "queen", "K": "king"}

N_STEPS = (17, 15, 10, 6, -6, -10, -15, -17)
K_STEPS = (1, -1, 8, -8, 9, 7, -7, -9)
DIAG = ((1, 1), (1, -1), (-1, 1), (-1, -1))
ORTHO = ((1, 0), (-1, 0), (0, 1), (0, -1))


def sq(name):
    return FILES.index(name[0]) + 8 * (int(name[1]) - 1)


def sq_name(i):
    return FILES[i % 8] + str(i // 8 + 1)


def white(p):
    return p.isupper()


class Position:
    __slots__ = ("b", "turn", "castle", "ep", "half", "full")

    def __init__(self, b, turn, castle, ep, half, full):
        self.b, self.turn, self.castle, self.ep, self.half, self.full = b, turn, castle, ep, half, full

    # ── setup ──────────────────────────────────────────────────────────────────────────────
    @classmethod
    def start(cls):
        return cls.from_fen(START)

    @classmethod
    def from_fen(cls, fen):
        parts = fen.split()
        rows = parts[0].split("/")
        b = ["."] * 64
        for r, row in enumerate(rows):
            f = 0
            for ch in row:
                if ch.isdigit():
                    f += int(ch)
                else:
                    b[(7 - r) * 8 + f] = ch
                    f += 1
        turn = parts[1] if len(parts) > 1 else "w"
        castle = "" if len(parts) < 3 or parts[2] == "-" else parts[2]
        ep = None if len(parts) < 4 or parts[3] == "-" else sq(parts[3])
        half = int(parts[4]) if len(parts) > 4 else 0
        full = int(parts[5]) if len(parts) > 5 else 1
        return cls(b, turn, castle, ep, half, full)

    def fen(self, clocks=True):
        rows = []
        for r in range(7, -1, -1):
            row, empty = "", 0
            for f in range(8):
                p = self.b[r * 8 + f]
                if p == ".":
                    empty += 1
                else:
                    row += (str(empty) if empty else "") + p
                    empty = 0
            rows.append(row + (str(empty) if empty else ""))
        s = f"{'/'.join(rows)} {self.turn} {self.castle or '-'} {sq_name(self.ep) if self.ep is not None else '-'}"
        return s + (f" {self.half} {self.full}" if clocks else "")

    def key(self):
        """What makes two positions 'the same' for repetitions."""
        return self.fen(clocks=False)

    # ── attacks and moves ──────────────────────────────────────────────────────────────────
    def attacked(self, s, by_white):
        """Is square s attacked by the side `by_white`?"""
        b = self.b
        f, r = s % 8, s // 8
        # pawns
        dr = -1 if by_white else 1
        for df in (-1, 1):
            ff, rr = f + df, r + dr
            if 0 <= ff < 8 and 0 <= rr < 8 and b[rr * 8 + ff] == ("P" if by_white else "p"):
                return True
        # knights
        for df, drr in ((1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1)):
            ff, rr = f + df, r + drr
            if 0 <= ff < 8 and 0 <= rr < 8 and b[rr * 8 + ff] == ("N" if by_white else "n"):
                return True
        # king
        for df in (-1, 0, 1):
            for drr in (-1, 0, 1):
                if df or drr:
                    ff, rr = f + df, r + drr
                    if 0 <= ff < 8 and 0 <= rr < 8 and b[rr * 8 + ff] == ("K" if by_white else "k"):
                        return True
        # sliders
        for dirs, pieces in ((DIAG, "BQ"), (ORTHO, "RQ")):
            want = pieces if by_white else pieces.lower()
            for df, drr in dirs:
                ff, rr = f + df, r + drr
                while 0 <= ff < 8 and 0 <= rr < 8:
                    p = b[rr * 8 + ff]
                    if p != ".":
                        if p in want:
                            return True
                        break
                    ff += df
                    rr += drr
        return False

    def king(self, is_white):
        return self.b.index("K" if is_white else "k")

    def in_check(self, is_white=None):
        w = self.turn == "w" if is_white is None else is_white
        return self.attacked(self.king(w), not w)

    def pseudo(self):
        b, me_white = self.b, self.turn == "w"
        out = []
        for s in range(64):
            p = b[s]
            if p == "." or white(p) != me_white:
                continue
            t = p.upper()
            f, r = s % 8, s // 8
            if t == "P":
                d = 8 if me_white else -8
                last = 7 if me_white else 0
                home = 1 if me_white else 6
                one = s + d
                if 0 <= one < 64 and b[one] == ".":
                    out.extend(self._pawn(s, one, last))
                    if r == home and b[one + d] == ".":
                        out.append((s, one + d, None))
                for df in (-1, 1):
                    ff = f + df
                    if not 0 <= ff < 8:
                        continue
                    t2 = s + d + df
                    if not 0 <= t2 < 64:
                        continue
                    q = b[t2]
                    if (q != "." and white(q) != me_white) or t2 == self.ep:
                        out.extend(self._pawn(s, t2, last))
            elif t == "N":
                for df, dr in ((1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1)):
                    ff, rr = f + df, r + dr
                    if 0 <= ff < 8 and 0 <= rr < 8:
                        q = b[rr * 8 + ff]
                        if q == "." or white(q) != me_white:
                            out.append((s, rr * 8 + ff, None))
            elif t == "K":
                for df in (-1, 0, 1):
                    for dr in (-1, 0, 1):
                        if df or dr:
                            ff, rr = f + df, r + dr
                            if 0 <= ff < 8 and 0 <= rr < 8:
                                q = b[rr * 8 + ff]
                                if q == "." or white(q) != me_white:
                                    out.append((s, rr * 8 + ff, None))
                out.extend(self._castles())
            else:
                dirs = DIAG if t == "B" else ORTHO if t == "R" else DIAG + ORTHO
                for df, dr in dirs:
                    ff, rr = f + df, r + dr
                    while 0 <= ff < 8 and 0 <= rr < 8:
                        q = b[rr * 8 + ff]
                        if q == ".":
                            out.append((s, rr * 8 + ff, None))
                        else:
                            if white(q) != me_white:
                                out.append((s, rr * 8 + ff, None))
                            break
                        ff += df
                        rr += dr
        return out

    @staticmethod
    def _pawn(s, t, last):
        if t // 8 == last:
            return [(s, t, p) for p in "QRBN"]
        return [(s, t, None)]

    def _castles(self):
        b, w = self.b, self.turn == "w"
        out = []
        base = 0 if w else 56
        if self.in_check(w):
            return out
        if ("K" if w else "k") in self.castle and b[base + 5] == b[base + 6] == "." \
                and not self.attacked(base + 5, not w) and not self.attacked(base + 6, not w):
            out.append((base + 4, base + 6, None))
        if ("Q" if w else "q") in self.castle and b[base + 1] == b[base + 2] == b[base + 3] == "." \
                and not self.attacked(base + 3, not w) and not self.attacked(base + 2, not w):
            out.append((base + 4, base + 2, None))
        return out

    def play(self, m):
        """The position after move m (a new Position)."""
        s, t, promo = m
        b = self.b[:]
        p = b[s]
        w = white(p)
        captured = b[t]
        b[t], b[s] = p, "."
        ep = None
        if p in "Pp":
            if t == self.ep:                                  # en passant: the pawn beside goes
                b[t - 8 if w else t + 8] = "."
            if abs(t - s) == 16:
                ep = (s + t) // 2
            if promo:
                b[t] = promo.upper() if w else promo.lower()
        if p in "Kk" and abs(t - s) == 2:                     # castling: the rook jumps over
            if t % 8 == 6:
                b[t - 1], b[t + 1] = b[t + 1], "."
            else:
                b[t + 1], b[t - 2] = b[t - 2], "."
        castle = self.castle
        for corner, right in ((0, "Q"), (7, "K"), (56, "q"), (63, "k")):
            if s == corner or t == corner:
                castle = castle.replace(right, "")
        if p == "K":
            castle = castle.replace("K", "").replace("Q", "")
        elif p == "k":
            castle = castle.replace("k", "").replace("q", "")
        half = 0 if p in "Pp" or captured != "." else self.half + 1
        full = self.full + (0 if w else 1)
        return Position(b, "b" if w else "w", castle, ep, half, full)

    def legal(self):
        me = self.turn == "w"
        out = []
        for m in self.pseudo():
            nxt = self.play(m)
            if not nxt.attacked(nxt.king(me), not me):
                out.append(m)
        return out

    def captured(self, m):
        """The piece m takes ('' for none), en passant included."""
        s, t, _ = m
        if self.b[t] != ".":
            return self.b[t]
        if self.b[s] in "Pp" and t == self.ep:
            return "p" if self.b[s] == "P" else "P"
        return ""

    # ── notation ───────────────────────────────────────────────────────────────────────────
    def san(self, m, legal=None):
        s, t, promo = m
        p = self.b[s].upper()
        after = self.play(m)
        suffix = ""
        if after.in_check():
            suffix = "#" if not after.legal() else "+"
        if p == "K" and abs(t - s) == 2:
            return ("O-O" if t % 8 == 6 else "O-O-O") + suffix
        cap = bool(self.captured(m))
        if p == "P":
            out = (FILES[s % 8] + "x" if cap else "") + sq_name(t)
            if promo:
                out += "=" + promo.upper()
            return out + suffix
        legal = legal if legal is not None else self.legal()
        twins = [x for x in legal if x[1] == t and x[0] != s and self.b[x[0]].upper() == p]
        dis = ""
        if twins:
            if all(x[0] % 8 != s % 8 for x in twins):
                dis = FILES[s % 8]
            elif all(x[0] // 8 != s // 8 for x in twins):
                dis = str(s // 8 + 1)
            else:
                dis = sq_name(s)
        return p + dis + ("x" if cap else "") + sq_name(t) + suffix

    def parse(self, text):
        """A move from 'e2e4', 'e7e8q' or SAN ('Nf3', 'O-O'); None if it isn't legal."""
        text = text.strip().replace("0", "O")
        legal = self.legal()
        low = text.lower()
        if len(low) in (4, 5) and low[0] in FILES and low[2] in FILES and low[1].isdigit() and low[3].isdigit():
            s, t = sq(low[:2]), sq(low[2:4])
            promo = low[4].upper() if len(low) == 5 else None
            for m in legal:
                if m[0] == s and m[1] == t and (m[2] == promo or (m[2] and not promo and m[2] == "Q")):
                    return m
            return None
        clean = text.rstrip("+#!?")
        for m in legal:
            if self.san(m, legal).rstrip("+#") == clean:
                return m
        return None

    # ── how it ends ────────────────────────────────────────────────────────────────────────
    def insufficient(self):
        rest = [p for p in self.b if p not in ".Kk"]
        if not rest:
            return True
        if len(rest) == 1 and rest[0] in "BbNn":
            return True
        if all(p in "Bb" for p in rest):                      # bishops all on one colour
            colours = {(i % 8 + i // 8) % 2 for i, p in enumerate(self.b) if p in "Bb"}
            return len(colours) == 1
        return False

    def status(self, history=()):
        """'play', 'checkmate' (the side to move lost), 'stalemate', 'fifty', 'repetition', 'material'."""
        if not self.legal():
            return "checkmate" if self.in_check() else "stalemate"
        if self.half >= 100:
            return "fifty"
        if self.insufficient():
            return "material"
        if list(history).count(self.key()) >= 3:
            return "repetition"
        return "play"


# ── Axo's play ─────────────────────────────────────────────────────────────────────────────
# piece-square tables (from white's side, a1 first): be in the middle, push pawns, castle
PST = {
    "P": [0] * 8 + [5, 10, 10, -20, -20, 10, 10, 5] + [5, -5, -10, 0, 0, -10, -5, 5] + [0, 0, 0, 20, 20, 0, 0, 0]
         + [5, 5, 10, 25, 25, 10, 5, 5] + [10, 10, 20, 30, 30, 20, 10, 10] + [50] * 8 + [0] * 8,
    "N": [-50, -40, -30, -30, -30, -30, -40, -50, -40, -20, 0, 5, 5, 0, -20, -40, -30, 5, 10, 15, 15, 10, 5, -30,
          -30, 0, 15, 20, 20, 15, 0, -30, -30, 5, 15, 20, 20, 15, 5, -30, -30, 0, 10, 15, 15, 10, 0, -30,
          -40, -20, 0, 0, 0, 0, -20, -40, -50, -40, -30, -30, -30, -30, -40, -50],
    "B": [-20, -10, -10, -10, -10, -10, -10, -20, -10, 5, 0, 0, 0, 0, 5, -10, -10, 10, 10, 10, 10, 10, 10, -10,
          -10, 0, 10, 10, 10, 10, 0, -10, -10, 5, 5, 10, 10, 5, 5, -10, -10, 0, 5, 10, 10, 5, 0, -10,
          -10, 0, 0, 0, 0, 0, 0, -10, -20, -10, -10, -10, -10, -10, -10, -20],
    "R": [0, 0, 0, 5, 5, 0, 0, 0] + [-5, 0, 0, 0, 0, 0, 0, -5] * 5 + [5, 10, 10, 10, 10, 10, 10, 5] + [0] * 8,
    "Q": [-20, -10, -10, -5, -5, -10, -10, -20, -10, 0, 5, 0, 0, 0, 0, -10, -10, 5, 5, 5, 5, 5, 0, -10,
          0, 0, 5, 5, 5, 5, 0, -5, -5, 0, 5, 5, 5, 5, 0, -5, -10, 0, 5, 5, 5, 5, 0, -10,
          -10, 0, 0, 0, 0, 0, 0, -10, -20, -10, -10, -5, -5, -10, -10, -20],
    "K": [20, 30, 10, 0, 0, 10, 30, 20, 20, 20, 0, 0, 0, 0, 20, 20, -10, -20, -20, -20, -20, -20, -20, -10,
          -20, -30, -30, -40, -40, -30, -30, -20] + [-30, -40, -40, -50, -50, -40, -40, -30] * 4,
}
MATE = 100000


def evaluate(pos):
    """Score for the side to move (centipawns)."""
    score = 0
    for i, p in enumerate(pos.b):
        if p == ".":
            continue
        t = p.upper()
        if white(p):
            score += VALUE[t] + PST[t][i]
        else:
            score -= VALUE[t] + PST[t][(7 - i // 8) * 8 + i % 8]
    return score if pos.turn == "w" else -score


class _Clock(Exception):
    pass


class Searcher:
    def __init__(self, deadline=None):
        self.deadline = deadline
        self.nodes = 0

    def order(self, pos, moves):
        def key(m):
            cap = pos.captured(m)
            return -(VALUE.get(cap.upper(), 0) * 10 - VALUE[pos.b[m[0]].upper()] // 10 if cap else 0) - (900 if m[2] == "Q" else 0)
        return sorted(moves, key=key)

    def quiesce(self, pos, alpha, beta, depth=0):
        self.nodes += 1
        stand = evaluate(pos)
        if stand >= beta:
            return beta
        alpha = max(alpha, stand)
        if depth > 4:
            return alpha
        me = pos.turn == "w"
        for m in self.order(pos, [m for m in pos.pseudo() if pos.captured(m)]):
            nxt = pos.play(m)
            if nxt.attacked(nxt.king(me), not me):
                continue
            score = -self.quiesce(nxt, -beta, -alpha, depth + 1)
            if score >= beta:
                return beta
            alpha = max(alpha, score)
        return alpha

    def search(self, pos, depth, alpha, beta, ply=0):
        self.nodes += 1
        if self.deadline and self.nodes % 256 == 0 and time.time() > self.deadline:
            raise _Clock()
        moves = pos.legal()
        if not moves:
            return -MATE + ply if pos.in_check() else 0
        if pos.half >= 100:
            return 0
        if depth <= 0:
            return self.quiesce(pos, alpha, beta)
        for m in self.order(pos, moves):
            score = -self.search(pos.play(m), depth - 1, -beta, -alpha, ply + 1)
            if score >= beta:
                return beta
            alpha = max(alpha, score)
        return alpha

    def root(self, pos, depth, first=None, exact=False):
        """Every root move with its score, best first. exact: a full window for each (the levels
        that pick among close moves need real scores); otherwise moves that can't beat the best
        so far are only known to be worse, and go after it."""
        moves = self.order(pos, pos.legal())
        if first in moves:                                # last iteration's best goes first
            moves.remove(first)
            moves.insert(0, first)
        scored = []
        alpha = -MATE * 2
        for m in moves:
            score = -self.search(pos.play(m), depth - 1, -MATE * 2, MATE * 2 if exact else -alpha, 1)
            if not exact and scored and score <= alpha:
                score = alpha - 1
            scored.append((score, m))
            alpha = max(alpha, score)
        scored.sort(key=lambda x: -x[0])
        return scored


# Axo's levels, weakest first: (depth, seconds, blunder noise in centipawns, chance of a random move).
# The Elo numbers are rough: checked by having the levels play each other (tests/test-chess.py
# --ladder), not against rated humans.
LEVELS = {
    "noob": (1, 0.5, 400, 0.85),           # just learned how the pieces move: mostly random
    "beginner": (1, 1.0, 250, 0.40),       # new to chess: sees a free piece now and then
    "elo500": (1, 1.0, 120, 0.12),         # about 500 Elo: takes what's hanging, blunders a lot
    "medium": (2, 2.0, 40, 0.05),          # about 900
    "hard": (3, 3.0, 0, 0),                # about 1300
    "expert": (5, 6.0, 0, 0),              # about 1600
    "grandmaster": (6, 8.0, 0, 0),         # Stockfish at full strength when it's installed
}
LEVEL_NAMES = {"noob": "Noob (just learned the moves)", "beginner": "New to chess", "elo500": "500 Elo",
               "medium": "Medium (~900)", "hard": "Hard (~1300)", "expert": "Expert (~1600)",
               "grandmaster": "Grandmaster (Stockfish)"}
ALIASES = {"easy": "beginner", "500": "elo500", "gm": "grandmaster", "new": "beginner"}   # older settings, short names


def level_of(name):
    name = (name or "").lower()
    name = ALIASES.get(name, name)
    return name if name in LEVELS else "medium"


def stockfish():
    return shutil.which("stockfish")


def _stockfish_move(pos, seconds=1.5, skill=20):
    exe = stockfish()
    if not exe:
        return None
    try:
        p = subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        p.stdin.write(f"uci\nsetoption name Skill Level value {skill}\nposition fen {pos.fen()}\n"
                      f"go movetime {int(seconds * 1000)}\n")
        p.stdin.flush()
        end = time.time() + seconds + 5
        best = None
        while time.time() < end:
            line = p.stdout.readline()
            if not line:
                break
            if line.startswith("bestmove"):
                best = line.split()[1]
                break
        p.kill()
        return pos.parse(best) if best else None
    except OSError:
        return None


def best_move(pos, level="medium", history=(), rng=None):
    """Axo's move (or None when the game is over)."""
    rng = rng or random.Random()
    moves = pos.legal()
    if not moves:
        return None
    if len(moves) == 1:
        return moves[0]
    level = level_of(level)
    depth, seconds, noise, wild = LEVELS[level]
    if level == "grandmaster":
        m = _stockfish_move(pos, 1.5)
        if m:
            return m
    if wild and rng.random() < wild:
        return rng.choice(moves)
    s = Searcher(time.time() + seconds)
    best = None
    scored = []
    for d in range(1, depth + 1):
        try:
            scored = s.root(pos, d, best, exact=bool(noise))
            best = scored[0][1]
        except _Clock:
            break
        if scored and abs(scored[0][0]) > MATE - 100:
            break                                          # a mate is a mate
    if not scored:
        return rng.choice(moves)
    if noise:
        noisy = [(sc + rng.uniform(-noise, noise), m) for sc, m in scored]
        noisy.sort(key=lambda x: -x[0])
        return noisy[0][1]
    # don't walk into a repetition draw when he's winning
    if history and scored[0][0] > 150:
        for sc, m in scored:
            if list(history).count(pos.play(m).key()) < 2 and sc > scored[0][0] - 60:
                return m
    return scored[0][1]


def hint(pos, history=()):
    """A good move for you (the Hint button): Axo thinking at 'hard'."""
    return best_move(pos, "hard", history, random.Random(1))


def assess(pos, seconds=0.2, depth=3):
    """How the game stands, in centipawns for white (the evaluation bar). A short search, so a
    hanging piece counts; a forced mate is ±MATE."""
    moves = pos.legal()
    if not moves:
        score = -MATE if pos.in_check() else 0
        return score if pos.turn == "w" else -score
    s = Searcher(time.time() + seconds)
    best, score = None, evaluate(pos)
    for d in range(1, depth + 1):
        try:
            scored = s.root(pos, d, best)
            best, score = scored[0][1], scored[0][0]
        except _Clock:
            break
    return score if pos.turn == "w" else -score


def pgn(sans, result="*", white="You", black="Axo", date=None, event="Chess with Axo"):
    """The game as PGN text (paste it into any chess site to look at it again)."""
    import datetime
    date = date or datetime.date.today().strftime("%Y.%m.%d")
    head = (f'[Event "{event}"]\n[Site "Auxo GNU/Linux"]\n[Date "{date}"]\n[White "{white}"]\n'
            f'[Black "{black}"]\n[Result "{result}"]\n\n')
    words = []
    for i, m in enumerate(sans):
        if i % 2 == 0:
            words.append(f"{i // 2 + 1}.")
        words.append(m)
    words.append(result)
    lines, line = [], ""
    for w in words:
        if len(line) + len(w) + 1 > 79:
            lines.append(line)
            line = w
        else:
            line = f"{line} {w}" if line else w
    lines.append(line)
    return head + "\n".join(lines) + "\n"


# ── what Axo says ──────────────────────────────────────────────────────────────────────────
LINES = {
    "start_white": ["You're white, so you go first. Good luck!", "Let's play! Your move.", "I'm ready. Go!"],
    "start_black": ["I'll go first then.", "I get to start! Watch this.", "White goes first. That's me."],
    "move": ["{san}. Your move!", "{san}. Hmm, I like that.", "There: {san}.", "{san}. Your turn!", "I'll go {san}.",
             "{san}. Let's see what you do.", "{piece} to {to}."],
    "capture": ["Got your {taken}!", "Thanks for the {taken}!", "{san}. Your {taken} is mine now.",
                "Yoink! One {taken}.", "I'll take that {taken}, thank you."],
    "lost_piece": ["Hey! That was my {taken}!", "Not my {taken}...", "Oof. My {taken}.", "I liked that {taken}.",
                   "Nice one. I didn't see that."],
    "lost_queen": ["MY QUEEN?! Okay. Okay. It's fine.", "Not the queen! Not the queen!"],
    "took_queen": ["Your queen! Sorry, not sorry.", "Got your queen! This is going well."],
    "check": ["Check!", "{san}. Check!", "Check! Watch your king."],
    "in_check": ["Uh oh. Check.", "Check? Let me think...", "Okay, okay, my king is fine."],
    "castle": ["Castling. My king is safer now.", "{san}! King tucked away."],
    "promote": ["New queen for me!", "Pawn to queen!"],
    "you_promote": ["You got a new queen. Uh oh.", "Promoted?! That's not fair... it's fair."],
    "think": ["Hmm...", "Let me think...", "Thinking...", "Ooh, tricky."],
    "axo_wins": ["Checkmate! Good game!", "Checkmate! I win this one. Rematch?", "Checkmate! Robots 1, humans 0."],
    "you_win": ["Checkmate. You win! Good game!", "You got me! Well played.", "Checkmate... I'll get you next time!"],
    "draw": ["It's a draw! Nobody wins.", "A draw. Good fight!"],
    "stalemate": ["Stalemate! It's a draw.", "Stalemate. Nobody can move, so it's a draw."],
    "resign": ["You resigned? We can start again any time.", "Good game! Want another?"],
    "undo": ["Okay, try that again.", "Take-back! Sure.", "Undo? I'll allow it."],
    "hint": ["Psst: try {san}.", "I'd play {san} there.", "Maybe {san}?"],
    # how he introduces himself at each level
    "level_noob": ["I just learned how the horsey moves! Go easy on me.", "Which one's the queen again? Oh, the big one."],
    "level_beginner": ["I'm new to chess, but I've been practising!", "I know all the moves now. Mostly."],
    "level_elo500": ["I've played a few games. I'm about 500 Elo!", "I know my openings. Well, one of them."],
    "level_medium": ["I'm getting pretty good at this.", "Let's have a proper game."],
    "level_hard": ["I've been studying. Careful.", "I'll be playing seriously now."],
    "level_expert": ["Expert mode. I see a few moves ahead.", "I won't go easy on you."],
    "level_grandmaster": ["Grandmaster mode. Good luck. You'll need it.", "I've been waiting for this."],
    # a noob's own moves
    "move_noob": ["{san}! Is that allowed? It's allowed.", "I'll move this one. It looked lonely.", "{piece} goes... here!",
                  "Wait, which way do pawns go? Oh, forward.", "{san}. I like the horsey best."],
    "move_beginner": ["{san}. I think that's good?", "{san}! My book says to do that.", "Hmm... {san}."],
}

# salty Axo (Settings → "Axo swears"): the same moments, with a mouth on him. Off unless you turn it on.
SALTY = {
    "start_white": ["You're white. Go on then, make your damn move.", "Your move. Don't take all fucking day.",
                    "Alright, let's do this shit. You first."],
    "start_black": ["I'm going first. Sit the hell down.", "My move first. Watch and learn, dumbass.",
                    "White starts. That's me, bitch."],
    "move": ["{san}. Your move, smartass.", "{san}. Hell yeah.", "{san}. Beat that, shithead.",
             "{san}. Your turn. Don't fuck it up.", "Damn right, {san}.", "{piece} to {to}. Suck it."],
    "capture": ["Got your damn {taken}!", "Your {taken}? Mine now, sucker.", "{san}. Bye-bye {taken}, asshole.",
                "Yoink! One shitty {taken}.", "Holy shit, free {taken}!"],
    "lost_piece": ["Son of a bitch, my {taken}!", "What the hell! My {taken}!", "Oh, fuck off. My {taken}.",
                   "Dammit, I loved that {taken}.", "Shit. Didn't see that one."],
    "lost_queen": ["MY QUEEN?! You absolute bastard.", "Not the fucking queen! NOT THE QUEEN!",
                   "Oh hell no. Oh HELL no. My queen."],
    "took_queen": ["Your queen! Holy shit, this is going great.", "Kiss your queen goodbye, asshole."],
    "check": ["Check, motherfucker!", "{san}. Check, bitch!", "Check! Cover your damn king."],
    "in_check": ["Oh shit. Check.", "Check? Goddammit.", "Fuck. Fine. My king's fine. It's FINE."],
    "castle": ["Castling. Try and get my king now, jackass.", "{san}! King's safe, suck it."],
    "promote": ["New queen, bitches!", "Pawn to fucking QUEEN!"],
    "you_promote": ["Another queen? Oh, screw you.", "Promoted?! That's bullshit. ...It's legal, but it's bullshit."],
    "think": ["Hmm...", "Shit, let me think...", "Thinking. Shut up.", "Ooh, you sneaky bastard."],
    "axo_wins": ["Checkmate! Get rekt!", "CHECKMATE, BITCH! Rematch? You'll need it.",
                 "Checkmate! Robots 1, dumbass humans 0."],
    "you_win": ["No no no NO! You son of a bitch!", "Checkmate?! Fuck this board! FUCK IT!",
                "You got me. I hate you. Good game. I HATE YOU."],
    "draw": ["A draw? What a load of crap.", "A draw. Well, that was a damn waste of time."],
    "stalemate": ["Stalemate?! Are you fucking kidding me?", "Stalemate. Nobody can move. Great. Just great."],
    "resign": ["You resigned? Ha! Chicken shit.", "Quitting already? Wuss. Want another?"],
    "undo": ["Take-back? Ugh, fine, you cheating bastard.", "Undo? Whatever. Try not to suck this time.",
             "Fine. Do it over. Jesus."],
    "hint": ["Psst, genius: try {san}.", "Play {san}, for fuck's sake.", "Oh my god. {san}. Obviously."],
    "level_noob": ["I just learned how the damn horsey moves.", "Which one's the queen? Oh, the big bitch."],
    "level_beginner": ["I'm new, but I'll still kick your ass.", "I know all the moves now. Mostly. Shut up."],
    "level_elo500": ["I'm about 500 Elo. Don't laugh, asshole.", "I know my openings. One of 'em. Whatever."],
    "level_medium": ["I'm pretty damn good at this.", "Let's have a proper fucking game."],
    "level_hard": ["I've been studying. You're screwed.", "Playing seriously now. Prepare to get wrecked."],
    "level_expert": ["Expert mode. I see your shitty plan coming.", "No mercy, dumbass."],
    "level_grandmaster": ["Grandmaster mode. You're fucked. Good luck.", "I've been waiting for this, sucker."],
    "move_noob": ["{san}! Is that allowed? Who the hell cares.", "I'll move this one. Screw it.",
                  "{piece} goes... here! Damn, I'm good.", "Which way do pawns go? Oh. Forward. Duh."],
    "move_beginner": ["{san}. I think that's good? Shut up, it's good.", "{san}! My book says so, dammit.",
                      "Hmm... {san}. Hell, why not."],
}


def axo_line(event, rng=None, salty=False, **kw):
    rng = rng or random.Random()
    lines = (SALTY.get(event) if salty else None) or LINES.get(event) or [""]
    text = rng.choice(lines)
    try:
        return text.format(**kw)
    except (KeyError, IndexError):
        return text.split("{")[0].strip() or "..."


def hello(level, you_white, rng=None, salty=False):
    """Axo's first words: whose move it is, and what kind of player he is today."""
    rng = rng or random.Random()
    return (axo_line("start_white" if you_white else "start_black", rng, salty)
            + " " + axo_line(f"level_{level_of(level)}", rng, salty))


def react(before, move, by_axo, history=(), rng=None, level="medium", salty=False):
    """What Axo says, and his mood, after a move: (text, mood) — moods are Axo's sprites."""
    rng = rng or random.Random()

    def line(event, **kw):
        return axo_line(event, rng, salty, **kw)
    after = before.play(move)
    san = before.san(move)
    taken = before.captured(move)
    piece = NAME[before.b[move[0]].upper()].capitalize()
    to = sq_name(move[1])
    hist = list(history) + [after.key()]
    st = after.status(hist)
    kw = {"san": san, "piece": piece, "to": to, "taken": NAME[taken.upper()] if taken else ""}
    if st == "checkmate":
        return (line("axo_wins"), "celebrate") if by_axo else (line("you_win"), "oops")
    if st == "stalemate":
        return line("stalemate"), "think"
    if st in ("fifty", "repetition", "material"):
        return line("draw"), "happy"
    if by_axo:
        if taken and taken.upper() == "Q":
            return line("took_queen", **kw), "celebrate"
        if after.in_check():
            return line("check", **kw), "excited"
        if move[2]:
            return line("promote", **kw), "celebrate"
        if taken:
            return line("capture", **kw), "happy"
        if before.b[move[0]] in "Kk" and abs(move[1] - move[0]) == 2:
            return line("castle", **kw), "happy"
        lv = level_of(level)
        if lv in ("noob", "beginner") and rng.random() < 0.6:
            return line(f"move_{lv}", **kw), "happy"
        return line("move", **kw), "idle"
    if taken and taken.upper() == "Q":
        return line("lost_queen", **kw), "oops"
    if after.in_check():
        return line("in_check", **kw), "oops"
    if move[2]:
        return line("you_promote", **kw), "oops"
    if taken:
        return line("lost_piece", **kw), "oops"
    return "", "watch"
