"""Axo's mini-games (Axo Jump, Minesweeper): the rules as plain Python (tested without a screen),
high scores, what Axo says, and his sprites as QImages.

  Jump()                      the runner: step(dt), jump(), state, score
  Mines(w, h, mines)          the board: open(x, y), flag(x, y), chord(x, y), state
  best(game, key) / record(game, key, value, lower=False)
"""
import json
import os
import random

SCORES = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "auxo", "games.json")


# ── high scores ───────────────────────────────────────────────────────────────────────────────
def _load():
    try:
        with open(SCORES) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def best(game, key="best"):
    return _load().get(game, {}).get(key)


def record(game, key, value, lower=False):
    """Keep value if it beats the old best (lower=True: smaller is better, like a time). True if it's new."""
    d = _load()
    old = d.get(game, {}).get(key)
    if old is not None and (value >= old if lower else value <= old):
        return False
    d.setdefault(game, {})[key] = value
    os.makedirs(os.path.dirname(SCORES), exist_ok=True)
    tmp = SCORES + ".tmp"
    with open(tmp, "w") as f:
        json.dump(d, f)
    os.replace(tmp, SCORES)
    return True


# ── Axo Jump ──────────────────────────────────────────────────────────────────────────────────
class Jump:
    """An endless runner. Units are pixels of a 320×180 world; Axo stays at x=40 and the world scrolls.
    Bugs crawl on the ground; later, glitch blocks float in the air (stay low, or jump past them).
    You can jump again in the air (a double jump). It gets faster as you go."""
    W, H = 320, 180
    GROUND = 150
    AXO_W, AXO_H = 16, 17
    GRAVITY = 900.0
    JUMP_V = -330.0

    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.reset()

    def reset(self):
        self.y = self.GROUND - self.AXO_H        # Axo's top
        self.vy = 0.0
        self.jumps = 0                           # 0 on the ground, up to 2 in the air
        self.speed = 120.0                       # world pixels per second
        self.dist = 0.0
        self.obstacles = []                      # [x, y, w, h, kind]
        self.next_at = 120.0
        self.state = "ready"                     # ready | run | over
        self.t = 0.0

    @property
    def score(self):
        return int(self.dist / 10)

    def jump(self):
        if self.state == "ready":
            self.state = "run"
        if self.state != "run":
            return False
        if self.jumps < 2:
            self.vy = self.JUMP_V * (1 if self.jumps == 0 else 0.85)
            self.jumps += 1
            return True
        return False

    def _spawn(self):
        x = self.W + 10
        late = self.dist > 2500
        if late and self.rng.random() < 0.3:     # a glitch block in the air
            self.obstacles.append([x, self.GROUND - 46, 14, 12, "glitch"])
        else:
            w = self.rng.choice((10, 12, 18 if self.dist > 1200 else 12))
            self.obstacles.append([x, self.GROUND - 10, w, 10, "bug"])
        gap = self.rng.uniform(150, 260) * (self.speed / 120.0) ** 0.5
        self.next_at = self.dist + gap

    def step(self, dt):
        """Advance dt seconds. Returns "hit" when Axo runs into something."""
        if self.state != "run":
            return None
        dt = min(dt, 0.05)
        self.t += dt
        self.speed = min(330.0, 120.0 + self.dist / 40.0)
        dx = self.speed * dt
        self.dist += dx
        for o in self.obstacles:
            o[0] -= dx
        self.obstacles = [o for o in self.obstacles if o[0] + o[2] > -5]
        if self.dist >= self.next_at:
            self._spawn()
        self.vy += self.GRAVITY * dt
        self.y += self.vy * dt
        floor = self.GROUND - self.AXO_H
        if self.y >= floor:
            self.y, self.vy, self.jumps = floor, 0.0, 0
        ax0, ax1, ay0, ay1 = 40 + 3, 40 + self.AXO_W - 3, self.y + 2, self.y + self.AXO_H - 1   # a fair hitbox
        for x, y, w, h, _k in self.obstacles:
            if ax0 < x + w and ax1 > x and ay0 < y + h and ay1 > y:
                self.state = "over"
                return "hit"
        return None


JUMP_LINES = {
    "start": ["Space to jump. Twice for a double jump!", "Bugs on the ground, glitches in the air. Let's go."],
    "over": ["Ow. That bug was rude.", "I tripped. Again?", "Bugs: 1, Axo: 0.", "I blame the lag."],
    "best": ["New best! I'm basically a pro.", "A new record! Screenshot it."],
    "milestone": ["{n} already!", "{n}! I'm getting faster.", "{n}. Don't blink."],
}


# ── Minesweeper ───────────────────────────────────────────────────────────────────────────────
LEVELS = {"easy": (9, 9, 10), "medium": (16, 16, 40), "hard": (30, 16, 99)}
LEVEL_NAMES = {"easy": "Easy", "medium": "Medium", "hard": "Hard"}


class Mines:
    """The board. The first cell you open is never a mine (nor are its neighbours)."""
    def __init__(self, w=9, h=9, mines=10, seed=None):
        self.w, self.h, self.n = w, h, min(mines, w * h - 9)
        self.rng = random.Random(seed)
        self.mine = [[False] * w for _ in range(h)]
        self.opened = [[False] * w for _ in range(h)]
        self.flagged = [[False] * w for _ in range(h)]
        self.placed = False
        self.state = "play"                      # play | won | lost
        self.boom = None                         # the mine you hit

    def neighbours(self, x, y):
        for j in (-1, 0, 1):
            for i in (-1, 0, 1):
                if (i or j) and 0 <= x + i < self.w and 0 <= y + j < self.h:
                    yield x + i, y + j

    def count(self, x, y):
        return sum(self.mine[b][a] for a, b in self.neighbours(x, y))

    def flags_left(self):
        return self.n - sum(map(sum, self.flagged))

    def _place(self, sx, sy):
        safe = {(sx, sy), *self.neighbours(sx, sy)}
        cells = [(x, y) for y in range(self.h) for x in range(self.w) if (x, y) not in safe]
        for x, y in self.rng.sample(cells, self.n):
            self.mine[y][x] = True
        self.placed = True

    def open(self, x, y):
        """Open a cell. Returns the cells that opened."""
        if self.state != "play" or self.flagged[y][x] or self.opened[y][x]:
            return []
        if not self.placed:
            self._place(x, y)
        if self.mine[y][x]:
            self.opened[y][x] = True
            self.state, self.boom = "lost", (x, y)
            return [(x, y)]
        out, todo = [], [(x, y)]
        while todo:                              # flood-fill the empty area
            cx, cy = todo.pop()
            if self.opened[cy][cx] or self.flagged[cy][cx]:
                continue
            self.opened[cy][cx] = True
            out.append((cx, cy))
            if self.count(cx, cy) == 0:
                todo.extend(n for n in self.neighbours(cx, cy) if not self.opened[n[1]][n[0]])
        if all(self.opened[j][i] or self.mine[j][i] for j in range(self.h) for i in range(self.w)):
            self.state = "won"
        return out

    def flag(self, x, y):
        if self.state == "play" and not self.opened[y][x]:
            self.flagged[y][x] = not self.flagged[y][x]

    def chord(self, x, y):
        """On an opened number with that many flags around it: open the rest of its neighbours."""
        if self.state != "play" or not self.opened[y][x]:
            return []
        ns = list(self.neighbours(x, y))
        if sum(self.flagged[b][a] for a, b in ns) != self.count(x, y):
            return []
        out = []
        for a, b in ns:
            out += self.open(a, b)
        return out


MINE_LINES = {
    "start": ["Left-click to open, right-click to flag. The first click is always safe.",
              "Numbers tell you how many mines touch that square."],
    "won": ["You found them all! I didn't even sweat. (I can't sweat.)", "Cleared! Nice and clean."],
    "lost": ["Boom. I felt that one.", "That square looked so innocent.", "Mines: 1, us: 0. Again?"],
    "best": ["A new best time!", "Fastest yet. I'm impressed."],
}


def line(table, key, rng=random, **kw):
    return rng.choice(table[key]).format(**kw)


# ── Axo as a QImage (from his desktop sprite art) ─────────────────────────────────────────────
def axo_image(mood="idle", frame=0, accent="#e11d2e", accent2="#ff5a3c", outfit="none"):
    """One frame of Axo as a QImage (22×24, transparent), in your accent and outfit."""
    from PyQt6.QtGui import QColor, QImage
    import auxo_axo_art as A
    pal = A.colours(accent, accent2)
    frames = A.strips().get(mood) or A.strips()["idle"]
    fr = frames[frame % len(frames)]
    img = QImage(A.W, A.H, QImage.Format.Format_ARGB32)
    img.fill(0)
    ox, oy = getattr(fr, "origin", (A.OX, A.OY))
    wear = {(ox + x, oy + y): c for x, y, c in A.outfit_pixels(outfit, pal)}
    for y, row in enumerate(fr):
        for x, ch in enumerate(row):
            c = wear.get((x, y)) or pal.get(ch)
            if c:
                img.setPixelColor(x, y, QColor(*c))
    return img, len(frames)
