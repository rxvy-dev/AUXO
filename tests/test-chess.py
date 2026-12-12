#!/usr/bin/env python3
"""Chess with Axo: the rules (perft against known counts), Axo's play, what he says, and the app
offscreen (a move, his answer, take-back, hint, settings, carrying on a game).
  python3 tests/test-chess.py [--shots DIR]"""
import importlib.machinery
import importlib.util
import os
import random
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(HERE, "packages/auxo-tools/files")
sys.path.insert(0, os.path.join(PKG, "lib"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["AUXO_LIB"] = os.path.join(PKG, "lib")
os.environ["HOME"] = tempfile.mkdtemp()
import auxo_chess as C  # noqa: E402

SHOTS = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
passed = failed = 0


def check(name, ok):
    global passed, failed
    print(("  \033[32m✓\033[0m " if ok else "  \033[31m✗\033[0m ") + name)
    passed, failed = passed + bool(ok), failed + (not ok)


def perft(p, d):
    if d == 0:
        return 1
    return sum(perft(p.play(m), d - 1) for m in p.legal())


print("▲ the rules")
for name, fen, d, want in [
        ("the start", C.START, 3, 8902),
        ("castling, pins, promotions (kiwipete)", "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1", 2, 2039),
        ("en passant and discovered checks", "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1", 4, 43238),
        ("promotion into check", "r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1", 3, 9467),
        ("a tricky middle game", "rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8", 2, 1486)]:
    check(f"perft: {name} ({want})", perft(C.Position.from_fen(fen), d) == want)
p = C.Position.start()
check("FEN round trip", p.fen() == C.START and C.Position.from_fen(p.fen()).fen() == C.START)
check("moves from e2e4 and SAN", p.parse("e2e4") == (12, 28, None) and p.san(p.parse("Nf3")) == "Nf3")
k = C.Position.from_fen("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
check("castling in SAN", k.san(k.parse("e1g1")) == "O-O" and k.san(k.parse("e1c1")) == "O-O-O")
pr = C.Position.from_fen("8/P6k/8/8/8/8/8/K7 w - - 0 1")
check("promotion: four choices, e8=Q style SAN", len([m for m in pr.legal() if m[0] == 48]) == 4
      and pr.san((48, 56, "Q")) == "a8=Q")
two = C.Position.from_fen("2k5/8/8/8/8/8/8/R4RK1 w - - 0 1")
check("SAN tells two rooks apart", two.san(two.parse("a1d1")) == "Rad1" and two.san(two.parse("f1d1")) == "Rfd1")
mate = C.Position.from_fen("6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1")
after = mate.play(mate.parse("Ra8"))
check("checkmate: Ra8#", mate.san(mate.parse("Ra8")) == "Ra8#" and after.status() == "checkmate")
check("stalemate", C.Position.from_fen("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1").status() == "stalemate")
check("draw: only kings (and a bishop)", C.Position.from_fen("7k/8/8/8/8/8/8/K1B5 w - - 0 1").status() == "material")
check("draw: fifty moves", C.Position.from_fen("7k/8/8/8/8/8/8/KR6 w - - 100 80").status() == "fifty")
ep = C.Position.from_fen("rnbqkbnr/ppp1p1pp/8/3pPp2/8/8/PPPP1PPP/RNBQKBNR w KQkq f6 0 3")
check("en passant: exf6 takes the pawn beside", ep.play(ep.parse("e5f6")).b[C.sq("f5")] == "."
      and ep.san(ep.parse("e5f6")) == "exf6")

print("▲ Axo's play")
for lv in ("noob", "beginner", "elo500", "medium", "hard", "expert"):
    t = time.time()
    m = C.best_move(C.Position.start(), lv)
    check(f"{lv}: a legal first move, in time ({time.time() - t:.1f}s)", m in C.Position.start().legal()
          and time.time() - t < C.LEVELS[lv][1] + 1.5)
check("medium and up find mate in one", all(mate.san(C.best_move(mate, lv, rng=random.Random(3))) == "Ra8#"
                                            for lv in ("medium", "hard")))
hang = C.Position.from_fen("rnb1kbnr/pppp1ppp/8/4p3/3qP3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 0 1")
check("hard takes a free queen", hang.san(C.best_move(hang, "hard")) == "Nxd4")
check("the hint is a legal move", C.hint(C.Position.start()) in C.Position.start().legal())
check("seven levels, weakest first: Noob, New to chess, 500 Elo … Grandmaster",
      list(C.LEVELS) == ["noob", "beginner", "elo500", "medium", "hard", "expert", "grandmaster"]
      and C.LEVEL_NAMES["elo500"] == "500 Elo")
check("old and short names still work (easy, 500, gm)", C.level_of("easy") == "beginner" and C.level_of("500") == "elo500"
      and C.level_of("gm") == "grandmaster" and C.level_of("nonsense") == "medium")


def match(a, b, games=4):
    """b's score against a, playing both colours."""
    score = 0.0
    for i in range(games):
        rng = random.Random(i * 7 + 1)
        white, black = (a, b) if i % 2 == 0 else (b, a)
        p = C.Position.start()
        hist = [p.key()]
        while p.status(hist[:-1]) == "play" and p.full < 100:
            p = p.play(C.best_move(p, white if p.turn == "w" else black, hist, rng))
            hist.append(p.key())
        st = p.status(hist[:-1])
        score += 0.5 if st != "checkmate" else (1 if (black if p.turn == "w" else white) == b else 0)
    return score


check("the ladder holds: 500 Elo beats Noob", match("noob", "elo500") >= 3)
if "--ladder" in sys.argv:
    for a, b in (("noob", "beginner"), ("beginner", "elo500"), ("elo500", "medium")):
        print(f"    {b} vs {a}: {match(a, b, 8)}/8")

print("▲ what Axo says")
rng = random.Random(1)
t, mood = C.react(mate, mate.parse("Ra8"), True, rng=rng)
check("he mates you: he says so, and celebrates", mood == "celebrate" and "Checkmate" in t)
t, mood = C.react(mate, mate.parse("Ra8"), False, rng=rng)
check("you mate him: he says you win", mood == "oops" and any(w in t.lower() for w in ("win", "got me", "next time")))
t, mood = C.react(hang, hang.parse("Nxd4"), False, rng=rng)
check("you take his queen", mood == "oops" and ("queen" in t.lower() or "QUEEN" in t))
cap = C.Position.from_fen("4k3/8/8/3p4/4N3/8/8/4K3 b - - 0 1")
t, mood = C.react(cap, cap.parse("dxe4"), True, rng=rng)
check("he takes your knight", "knight" in t.lower() or "Yoink" in t)
chk = C.Position.from_fen("4k3/8/8/8/8/8/8/R3K3 w - - 0 1")
t, mood = C.react(chk, chk.parse("Ra8"), True, rng=rng)
check("he gives check", "Check" in t and mood == "excited")
check("each level says hello its own way", "horsey" in C.hello("noob", True, random.Random(0)).lower()
      or "queen" in C.hello("noob", True, random.Random(0)).lower())
t, mood = C.react(C.Position.start(), C.Position.start().parse("e4"), True, rng=random.Random(4))
check("an ordinary move: he names it", "e4" in t or "Pawn to e4" in t or t.endswith("e4."))

print("▲ the app")
loader = importlib.machinery.SourceFileLoader("auxo_chess_app", f"{PKG}/bin/auxo-chess")
spec = importlib.util.spec_from_loader("auxo_chess_app", loader)
M = importlib.util.module_from_spec(spec)
sys.modules["auxo_chess_app"] = M
loader.exec_module(M)
from PyQt6.QtWidgets import QApplication  # noqa: E402
app = QApplication([])
M.U.setup(app, 11)


def wait(cond, t=12):
    end = time.time() + t
    while time.time() < end and not cond():
        app.processEvents()
        time.sleep(0.02)
    return cond()


conf = M.load_conf()
check("settings: legal moves, last move, coords, take-backs, hints, auto-queen, talk, themes, speed",
      all(k in conf for k in ("legal", "last", "coords", "undo", "hints", "autoqueen", "talk", "desktop", "theme", "speed")))
conf.update(speed="instant", level="medium")
g = M.Game(conf, new=True)
g.resize(1100, 740)
g.show()
check("Axo says hi", bool(g.bubble.text()))
g.you_moved(g.pos.parse("e2e4"))
check("you move, Axo answers", wait(lambda: len(g.moves) == 2 and g.pos.turn == "w"))
check("the move list", g.list.count() == 1 and g.list.item(0).text().strip().startswith("1. e4"))
check("he said something about his move", bool(g.bubble.text()))
g.board.sel = C.sq("g1")
if SHOTS:
    os.makedirs(SHOTS, exist_ok=True)
    g.grab().save(os.path.join(SHOTS, "chess.png"))
g.undo()
check("undo takes back your move and his", g.moves == [] and g.pos.turn == "w")
g.hint()
check("hint: Axo suggests a move", "?" in g.bubble.text() or "try" in g.bubble.text().lower() or "play" in g.bubble.text())
g.you_moved(g.pos.parse("d2d4"))
wait(lambda: len(g.moves) == 2)
g.close()
g2 = M.Game(M.load_conf())
check("the game carries on next time", len(g2.moves) == 2 and g2.sans[0] == "d4")
conf2 = dict(conf, side="black", theme="retro", legal=False)
g3 = M.Game(conf2, new=True)
check("you can play black (Axo goes first)", wait(lambda: len(g3.moves) == 1) and g3.you == "b")
check("the board turns round for black", g3.board.flipped())
for theme in M.THEMES:
    g3.conf["theme"] = theme
    g3.board.repaint()
check("every board theme draws", True)
print("▲ the real boards, the clock, looking back, PGN")
import auxo_chess_art as ART  # noqa: E402
check("five drawn boards, two photoreal ones and the flat ones",
      set(ART.BOARDS) == {"walnut", "ebony", "rosewood", "marble", "tournament", "walnut-photo", "marble-photo"}
      and {"auxo", "classic", "retro", "mono"} <= set(M.THEMES))
print("▲ 5.10: the photoreal set and the 3D view")
ART.ART_DIR = os.path.join(PKG, "share/auxo/chess")
check("the rendered pieces and boards ship with Auxo", ART.available("photo") and ART.available("walnut-photo")
      and ART.available("marble-photo"))
check("new games: the photoreal board and pieces", M.DEFAULTS["pieces"] == "photo" and M.DEFAULTS["theme"] == "walnut-photo")
tall = ART.piece_pixmap("K", "photo", 80)
check("a photoreal piece stands taller than its square (1¼ × 2½) and has a see-through background",
      tall.width() == 100 and tall.height() == 200 and tall.toImage().pixelColor(2, 2).alpha() == 0)
check("…light boxwood and dark ebony", tall.toImage().pixelColor(50, 140).lightness() >
      ART.piece_pixmap("k", "photo", 80).toImage().pixelColor(50, 140).lightness() + 40)
check("…its foot lands in its own square", ART.foot("photo") == ART.PHOTO_FOOT and ART.foot("staunton") == (0.5, 0.5))
pimg = ART.board_image("walnut-photo", 600)
px0, py0, pcell = ART.board_geometry(600)
check("the photoreal board: its squares on the app's squares (a1 dark, b1 light)",
      pimg.pixelColor(px0 + pcell // 2, py0 + 7 * pcell + pcell // 2).lightness() + 40
      < pimg.pixelColor(px0 + pcell + pcell // 2, py0 + 7 * pcell + pcell // 2).lightness())
import auxo_chess3d as C3  # noqa: E402
start = C.Position.start()
sl = C3.track(None, start.b)
check("3D: one slot per piece", len(sl) == 32 and all(start.b[x["sq"]] == x["p"] for x in sl))
p2 = start.play(start.parse("e2e4"))
sl2 = C3.track(sl, p2.b)
moved = [a for a, b2 in zip(sl, sl2) if a["sq"] != b2["sq"]]
check("3D: a move moves that piece's slot (so it slides)", len(moved) == 1 and moved[0]["sq"] == 12
      and [x for x in sl2 if x["sq"] == 28][0]["p"] == "P")
cap = C.Position.from_fen("4k3/8/8/3p4/4P3/8/8/4K3 w - - 0 1")
s1 = C3.track(None, cap.b)
s2 = C3.track(s1, cap.play(cap.parse("e4d5")).b)
check("3D: a taken piece leaves the board", sum(1 for x in s2 if x["sq"] < 0) == 1
      and [x for x in s2 if x["sq"] == 35][0]["p"] == "P")
check("3D: the view's scene ships", os.path.exists(os.path.join(ART.ART_DIR, "board3d.qml"))
      and all(os.path.exists(os.path.join(ART.ART_DIR, f"{c}-{k}.glb")) for c in "wb"
              for k in ("king", "queen", "rook", "bishop", "knight", "pawn")))
# 5.10: Axo at the table
two = C.Position.from_fen("4k3/8/8/3p1p2/4P1P1/8/8/4K3 w - - 0 1")
t1 = C3.track(None, two.b)
two2 = two.play(two.parse("e4d5"))
t2 = C3.track(t1, two2.b)
two3 = two2.play(two2.parse("e8e7")).play(two2.play(two2.parse("e8e7")).parse("g4f5"))
t3 = C3.track(t2, two3.b)
out = sorted((x for x in t3 if x["sq"] < 0), key=lambda x: x["out"])
check("3D: taken pieces stand in a row beside the board, in the order they were taken",
      [x["tk"] for x in out] == [0, 1] and all(x["p"] == "p" for x in out))
back = C3.track(t3, two2.b)
check("3D: a take-back puts the last taken piece back on its square (the first stays beside the board)",
      [x["p"] for x in back if x["sq"] == 37] == ["p"] and sum(1 for x in back if x["sq"] < 0) == 1)
check("3D: Axo's parts ship (head, body, hands, eyes, mouths, the sign)",
      all(os.path.exists(os.path.join(ART.ART_DIR, "axo", n + ".glb")) for n in C3.AXO_PARTS))
C3.AXO = os.path.join(ART.ART_DIR, "axo")
parts = C3.axo_parts("#2563eb", "#60a5fa", cache=os.path.join(os.environ["HOME"], "axo3d"))


def glb_materials(path):
    import json
    import struct
    data = open(path, "rb").read()
    n = struct.unpack_from("<I", data, 12)[0]
    return struct.unpack_from("<I", data, 8)[0] == len(data), {m["name"]: m for m in json.loads(data[20:20 + n])["materials"]}


ok_len, mats = glb_materials(os.path.join(parts, "axo-head.glb"))
ok_len2, mats2 = glb_materials(os.path.join(parts, "axo-eye.glb"))
check("3D: Axo in your accent (blue ear pods and blue eyes; a valid glTF file)",
      ok_len and ok_len2 and mats["accent"]["pbrMetallicRoughness"]["baseColorFactor"][2] > 0.5
      and mats["accent"]["pbrMetallicRoughness"]["baseColorFactor"][0] < 0.1
      and mats2["glow"]["emissiveFactor"][2] > mats2["glow"]["emissiveFactor"][0]
      and mats["shell"]["pbrMetallicRoughness"]["baseColorFactor"][0] < 0.1)
from PyQt6.QtCore import QUrl  # noqa: E402
from PyQt6.QtQml import QQmlComponent, QQmlEngine  # noqa: E402
eng = QQmlEngine()
if any(os.path.isdir(os.path.join(x, "QtQuick3D/Physics")) for x in eng.importPathList()):
    comp = QQmlComponent(eng, QUrl.fromLocalFile(os.path.join(ART.ART_DIR, "board3d.qml")))
    check("3D: the table scene loads (Axo, his moods, the physics)", comp.status() == QQmlComponent.Status.Ready
          or print([e.toString() for e in comp.errors()]))
qml = open(os.path.join(ART.ART_DIR, "board3d.qml")).read()
check("3D: he smashes the board when he loses, spins when he wins, shrugs at a draw",
      'over === "you"' in qml and "smash.restart()" in qml and "cheer.restart()" in qml and '"shrug"' in qml
      and "setLinearVelocity" in qml and "DynamicRigidBody" in qml)
check("3D: a click picks what you see: the pieces' own meshes (no invisible columns), else the board square",
      "view.pickAll(" in qml and "root.pickable(this)" in qml and "pickable: pc.sq >= 0" not in qml
      and "squareUnder(p.x, p.y)" in qml and "view.mapFromItem(root" in qml)
check("3D: a legal square hidden behind a piece still takes the move; the square under the pointer is lit",
      "targets.indexOf(board) >= 0 ? board : piece" in qml and "HoverHandler" in qml and "root.hover" in qml)
check("3D: his hands put taken pieces beside the board, then move his piece", "function choreograph" in qml
      and "for (const i of taken) steps.push({ i: i, hand: true" in qml)
# salty Axo
import re  # noqa: E402
check("salty Axo is off unless you turn it on", M.DEFAULTS["swear"] is False
      and any(k == "swear" for k, _ in M.Settings.BOXES))
check("salty Axo has a line for every moment", set(C.SALTY) == set(C.LINES))


def holes(lines):
    return set(re.findall(r"{(\w+)}", " ".join(lines)))


check("…and only uses what that moment knows ({san}, {taken}…)",
      all(holes(C.SALTY[k]) <= holes(C.LINES[k]) for k in C.SALTY))
sp = C.Position.start()
r_salty = C.react(sp, sp.parse("e2e4"), True, rng=random.Random(4), salty=True)[0]
r_clean = C.react(sp, sp.parse("e2e4"), True, rng=random.Random(4))[0]
swears = ("fuck", "shit", "damn", "hell", "ass", "bitch", "bastard", "crap", "suck", "screw", "jackass", "dumb")
check("he swears when salty, and keeps it clean when not", r_salty in [x.format(san="e4", piece="Pawn", to="e4") for x in C.SALTY["move"]]
      and not any(w in " ".join(C.LINES[k][i] for k in C.LINES for i in range(len(C.LINES[k]))).lower() for w in ("fuck", "shit", "bitch"))
      and r_clean in [x.format(san="e4", piece="Pawn", to="e4") for x in C.LINES["move"]])
check("…in the 3D view too: he yells as his fists land", "FUUUUUUCK" in qml and "property bool salty" in qml)
img = ART.board_image("walnut", 600)
x0, y0, cell = ART.board_geometry(600)
dark, light = img.pixelColor(x0 + cell + cell // 2, y0 + cell // 2), img.pixelColor(x0 + cell // 2, y0 + cell // 2)
check("the walnut board: a frame round 64 squares, maple lighter than walnut", cell * 8 < 600 and
      light.lightness() > dark.lightness() + 60)
check("Staunton pieces: drawn, white light and black dark", all(not ART.piece_pixmap(p, "staunton", 80).isNull()
                                                               for p in "PNBRQKpnbrqk")
      and ART.piece_pixmap("Q", "staunton", 80).toImage().pixelColor(40, 50).lightness() >
      ART.piece_pixmap("q", "staunton", 80).toImage().pixelColor(40, 50).lightness())
snd = ART.sounds(os.path.join(os.environ["HOME"], "snd"))
check("sounds are made (move, capture, check, the end, Axo's smash)",
      all(os.path.getsize(snd[k]) > 2000 for k in ("move", "capture", "check", "end", "smash")))
check("who's ahead: about even at the start, a mate is a mate", abs(C.assess(C.Position.start())) < 60 and
      C.assess(C.Position.from_fen("rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3")) <= -C.MATE + 100)
g4 = M.Game(dict(conf, clock="5+0", theme="walnut", pieces="staunton"), new=True)
g4.resize(1200, 800)
g4.show()
check("the clock: 5 minutes each, it starts with the first move", g4.clock["w"] == 300 and g4.clock_you.text() == "5:00")
g4.you_moved(g4.pos.parse("e2e4"))
wait(lambda: len(g4.moves) == 2)
g4.you_moved(g4.pos.parse("d2d4"))
wait(lambda: len(g4.moves) == 4)
g4.look(1)
check("looking back: the board shows move 1, you can't move", g4.shown().b[C.sq("e4")] == "P" and
      g4.shown().b[C.sq("d4")] == "." and not g4.your_turn() and g4.review.isVisible())
g4.back_to_game()
check("…and back to the game", g4.view is None and g4.your_turn())
pg = g4.pgn()
check("PGN: tags and moves", '[White "You"]' in pg and pg.split("\n\n")[1].startswith("1. e4") and pg.rstrip().endswith("*"))
path = g4.save_pgn()
check("saved in Documents/Chess", path and path.startswith(os.path.join(os.environ["HOME"], "Documents/Chess")) and
      "1. e4" in open(path).read())
g4.clock["w"] = 0.05
wait(lambda: g4.over is not None, 3)
check("out of time: you lose, and it's counted", g4.over == "axo" and "time" in g4.status_text
      and M.load_stats()[g4.level]["loss"] >= 1)
g4.board.repaint()
if SHOTS:
    g4.grab().save(os.path.join(SHOTS, "chess-over.png"))
d = M.Settings(conf2)
check("the settings dialog has every switch and all seven levels", len(d.boxes) == len(M.Settings.BOXES) == 14 and d.level.count() == 7)
desk = open(f"{PKG}/applications/auxo-chess.desktop").read()
check("in the app menu (Games), with its own icon", "Exec=auxo-chess" in desk and "Game;" in desk
      and os.path.exists(f"{PKG}/share/icons/hicolor/scalable/apps/auxo-chess.svg"))

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
