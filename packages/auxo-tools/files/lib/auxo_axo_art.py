"""Axo's pixel art for the desktop: every mood as a strip of animation frames, in your accent.

Axo is 16×17 pixels (the same robot as in the installer and the terminal). On the desktop he sits in
a 22×24 frame so there's room for what goes around him: Zzz, music notes, confetti, dots.

  strips(accent)               {mood: [frame, …]}, a frame is 24 rows of 22 characters
  write_strips(dest, accent)   dest/axo-MOOD.png (frames side by side) + dest/axo.json (frame counts)

Pixel codes: . clear  k visor black  d shell  g shine  r dark accent  R accent  a second accent
w white  y yellow (confetti).
"""
import json
import os

W, H = 22, 24          # one frame
OX, OY = 3, 5          # where Axo's 16×17 body sits in the frame

HEAD = [
    "........R.......",
    "........d.......",
    "...gdddddddddd..",
    "..gddddddddddddd",
    ".rdkkkkkkkkkkkdr",
]
FACES = {   # the three rows inside the visor
    "wave": [".rdkRRkkkkRRkkdr", ".rdkRRkkkkRRkkdr", ".rdkkkkRRkkkkkdr"],
    "idle": [".rdkRRkkkkRRkkdr", ".rdkRRkkkkRRkkdr", ".rdkkkkkkkkkkkdr"],
    "blink": [".rdkkkkkkkkkkkdr", ".rdkRRkkkkRRkkdr", ".rdkkkkkkkkkkkdr"],
    "happy": [".rdkkRkkkkRkkkdr", ".rdkRkRkkRkRkkdr", ".rdkkkRRRRkkkkdr"],
    "sleepy": [".rdkkkkkkkkkkkdr", ".rdkRRkkkkRRkkdr", ".rdkkkkkRkkkkkdr"],
    "yawn": [".rdkkkkkkkkkkkdr", ".rdkRRkkkkRRkkdr", ".rdkkkkRRRkkkkdr"],
    "yawnwide": [".rdkRRkkkkRRkkdr", ".rdkkkkRRRkkkkdr", ".rdkkkkRRRkkkkdr"],
    "think": [".rdkkRRkkkkRRkdr", ".rdkkkkkkkkkkkdr", ".rdkkkkkkRRkkkdr"],
    "oops": [".rdkRkkkkkkRkkdr", ".rdkkRkkkkRkkkdr", ".rdkkkkRRkkkkkdr"],
    "lookl": [".rdRRkkkkRRkkkdr", ".rdRRkkkkRRkkkdr", ".rdkkkkkkkkkkkdr"],
    "lookr": [".rdkkkRRkkkkRRdr", ".rdkkkRRkkkkRRdr", ".rdkkkkkkkkkkkdr"],
    "focus": [".rdkkkkkkkkkkkdr", ".rdkRRRkkRRRkkdr", ".rdkkkkkkkkkkkdr"],
}
NECK = [".rdkkkkkkkkkkkdr", "..dddddddddddddd", "...dddddddddddd.", "......dddddd...."]
ARMS = {   # the two rows with the arms
    "down": ["..d..ddddRdd..d.", ".dd..dddRdRd..dd"],
    "none": [".....ddddRdd....", ".....dddRdRd...."],
}
TAIL = ["......dddddd....", ".......rRRr.....", "........RR......"]
TAIL_FLICKER = ["......dddddd....", "........RR......", "........r......."]


def _canvas():
    return [["."] * W for _ in range(H)]


def _put(c, x, y, rows):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != "." and 0 <= x + i < W and 0 <= y + j < H:
                c[y + j][x + i] = ch


def body(face="idle", arms="down", flicker=False):
    return HEAD + FACES[face] + NECK + ARMS[arms] + (TAIL_FLICKER if flicker else TAIL)


def frame(face="idle", arms="down", dx=0, dy=0, flicker=False, extras=()):
    """One frame. extras: (x, y, rows) drawn on top, in frame coordinates."""
    c = _canvas()
    _put(c, OX + dx, OY + dy, body(face, "none" if arms in ("up", "cover", "wave") else arms, flicker))
    bx, by = OX + dx, OY + dy
    if arms == "up":                       # both arms in the air
        _put(c, bx - 1, by + 1, ["d", "dd", ".d"])
        _put(c, bx + 15, by + 1, [".d", "dd", "d."])
    elif arms == "wave":                   # the right one waving
        _put(c, bx, by + 12, ["..d", ".dd"])
        _put(c, bx + 15, by, [".R", "dd", "d."])
    elif arms == "cover":                  # hands over the visor (hiding)
        _put(c, bx + 2, by + 5, ["dddd....dddd", "dddd....dddd"])
    for x, y, rows in extras:
        _put(c, x, y, rows)
    return ["".join(r) for r in c]


Z = ["wwww", "..w.", ".w..", "wwww"]
z = ["www", ".w.", "www"]
NOTE2 = [".aa", ".a.", "aa."]
DOT = ["w"]


def strips():
    """Every mood → its frames (each a list of 24 strings)."""
    f = frame
    return {
        # floating in place: a slow bob, a blink now and then
        "idle": [f(), f(dy=-1), f(dy=-1, flicker=True), f(), f(face="blink"), f(dy=-1)],
        # moving along (the shell moves him; this is the hover)
        "walk": [f(dy=-1), f(flicker=True), f(dy=-1), f(dy=1, flicker=True)],
        "wave": [f(face="wave", arms="wave"), f(face="wave", arms="wave", dy=-1),
                 f(face="happy", arms="wave"), f(face="wave", arms="wave", dy=-1)],
        # late at night: eyes shut, Zzz floating up
        "sleepy": [f(face="sleepy", dy=1, extras=[(17, 4, z)]),
                   f(face="sleepy", dy=1, extras=[(18, 2, z)]),
                   f(face="sleepy", dy=2, extras=[(18, 0, Z)]),
                   f(face="sleepy", dy=2, extras=[(16, 3, z)])],
        # the morning yawn
        "yawn": [f(face="sleepy"), f(face="yawn", dy=-1), f(face="yawnwide", arms="up", dy=-1),
                 f(face="yawnwide", arms="up", dy=-1), f(face="yawn"), f(face="blink")],
        # updates and installs: bouncing
        "excited": [f(face="happy", arms="up", dy=-2), f(face="happy", arms="up", dy=0, flicker=True),
                    f(face="happy", arms="up", dy=-2), f(face="happy", dy=1)],
        # it worked: confetti
        "celebrate": [f(face="happy", arms="up", dy=-2, extras=[(1, 2, ["y"]), (20, 6, ["a"]), (4, 0, ["R"])]),
                      f(face="happy", arms="up", dy=-1, extras=[(2, 5, ["a"]), (19, 2, ["y"]), (11, 0, ["w"])]),
                      f(face="happy", arms="up", dy=-2, extras=[(0, 8, ["R"]), (20, 1, ["w"]), (6, 1, ["y"])]),
                      f(face="happy", arms="up", dy=0, extras=[(2, 3, ["w"]), (18, 7, ["R"]), (15, 0, ["a"])])],
        # a game is on: hands over the eyes, sinking low
        "hide": [f(face="idle", arms="cover", dy=2), f(face="idle", arms="cover", dy=3),
                 f(face="lookr", dy=3), f(face="idle", arms="cover", dy=3)],
        # you're coding: eyes following along
        "watch": [f(face="lookl"), f(face="lookl"), f(face="focus"), f(face="lookr"), f(face="lookr"),
                  f(face="blink")],
        # music: swaying, notes
        "dance": [f(face="happy", dx=-1, extras=[(18, 3, NOTE2)]), f(face="happy", dy=-1, arms="up"),
                  f(face="happy", dx=1, extras=[(0, 2, NOTE2)]), f(face="happy", dy=-1, arms="up")],
        # working something out: dots
        "think": [f(face="think", extras=[(16, 3, DOT)]), f(face="think", extras=[(16, 3, DOT), (18, 2, DOT)]),
                  f(face="think", extras=[(16, 3, DOT), (18, 2, DOT), (20, 1, DOT)]), f(face="think")],
        # an error: a little shake
        "oops": [f(face="oops", dx=-1), f(face="oops", dx=1), f(face="oops", dx=-1), f(face="oops")],
        "happy": [f(face="happy"), f(face="happy", dy=-1), f(face="happy", dy=-1, flicker=True), f(face="happy")],
    }


def colours(accent="#e11d2e", accent2="#ff5a3c"):
    def rgb(h):
        h = h.lstrip("#")
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    a, b = rgb(accent), rgb(accent2)
    return {"k": (10, 8, 12, 255), "d": (44, 40, 48, 255), "g": (110, 104, 118, 255),
            "r": (int(a[0] * .6), int(a[1] * .6), int(a[2] * .6), 255), "R": a + (255,), "a": b + (255,),
            "w": (240, 240, 240, 255), "y": (250, 204, 21, 255)}


OUTLINE = (200, 192, 210, 90)   # a soft light edge, so Axo shows on a dark wallpaper


def write_strips(dest, accent="#e11d2e", accent2="#ff5a3c", scale=1, outline=True):
    """axo-MOOD.png (frames side by side, `scale`× pixels) and axo.json, in dest."""
    from auxo_plymouth import png
    os.makedirs(dest, exist_ok=True)
    pal = colours(accent, accent2)
    meta = {"w": W * scale, "h": H * scale, "moods": {}}
    for mood, frames in strips().items():
        n = len(frames)

        def px(x, y, frames=frames):
            fx, x0 = divmod(x // scale, W)
            fr, y0 = frames[fx], y // scale
            ch = fr[y0][x0]
            if ch == "." and outline and any(0 <= x0 + i < W and 0 <= y0 + j < H and fr[y0 + j][x0 + i] in "kdgrR"
                                             for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                return OUTLINE
            return pal.get(ch, (0, 0, 0, 0))
        png(os.path.join(dest, f"axo-{mood}.png"), W * n * scale, H * scale, px)
        meta["moods"][mood] = n
    with open(os.path.join(dest, "axo.json"), "w") as f:
        json.dump(meta, f)
    return meta
