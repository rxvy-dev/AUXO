"""Auxo Music's library: find the songs in your Music folder, read their tags and cover art,
group them into albums and artists, and keep playlists (plain .m3u files) and liked songs.

  Library(root).scan()        → library.songs (dicts), .albums(), .artists()
  bands(samples, n)           → n bar heights 0..1 for the visualizer (a small DFT, no numpy needed)
"""
import json
import math
import os
import re

EXTS = (".mp3", ".flac", ".ogg", ".opus", ".m4a", ".aac", ".wav", ".wma")
STATE = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "auxo", "music.json")


def _num(v):
    m = re.match(r"\d+", str(v or ""))
    return int(m.group()) if m else 0


def read_tags(path):
    """title, artist, album, track, length (s), has_cover; from the tags when mutagen is there, else the path."""
    stem = os.path.splitext(os.path.basename(path))[0]
    parent = os.path.basename(os.path.dirname(path))
    grand = os.path.basename(os.path.dirname(os.path.dirname(path)))
    m = re.match(r"^\s*(\d{1,3})[\s.\-_]+(.*)$", stem)
    t = {"path": path, "title": (m.group(2) if m else stem).strip() or stem, "track": int(m.group(1)) if m else 0,
         "album": parent or "Unknown album", "artist": grand if grand and grand != "Music" else "Unknown artist",
         "length": 0, "cover": False}
    try:
        import mutagen
        f = mutagen.File(path, easy=True)
        if f is not None:
            g = lambda k: (f.get(k) or [""])[0]   # noqa: E731
            t["title"] = g("title") or t["title"]
            t["artist"] = g("albumartist") or g("artist") or t["artist"]
            t["album"] = g("album") or t["album"]
            t["track"] = _num(g("tracknumber")) or t["track"]
            t["length"] = int(getattr(getattr(f, "info", None), "length", 0) or 0)
        t["cover"] = bool(cover_bytes(path, peek=True))
    except Exception:  # noqa: BLE001 — a broken file is just shown by its name
        pass
    if not t["cover"]:
        t["cover"] = bool(folder_cover(path))
    return t


def folder_cover(path):
    d = os.path.dirname(path)
    for name in ("cover", "folder", "front", "album", "Cover", "Folder", "Front"):
        for ext in (".jpg", ".jpeg", ".png", ".webp"):
            p = os.path.join(d, name + ext)
            if os.path.exists(p):
                return p
    return None


def cover_bytes(path, peek=False):
    """The cover picture embedded in the file (or None)."""
    try:
        import mutagen
        f = mutagen.File(path)
    except Exception:  # noqa: BLE001
        return None
    if f is None:
        return None
    tags = getattr(f, "tags", None)
    try:
        if tags is not None and hasattr(tags, "getall"):           # MP3 (ID3 APIC)
            pics = tags.getall("APIC")
            if pics:
                return pics[0].data
        if getattr(f, "pictures", None):                           # FLAC
            return f.pictures[0].data
        if tags is not None and "covr" in tags:                    # MP4
            return bytes(tags["covr"][0])
        if tags is not None and "metadata_block_picture" in tags:  # Ogg/Opus
            import base64
            from mutagen.flac import Picture
            return Picture(base64.b64decode(tags["metadata_block_picture"][0])).data
    except Exception:  # noqa: BLE001
        return None
    return None


class Library:
    def __init__(self, root=None):
        self.root = root or os.path.join(os.path.expanduser("~"), "Music")
        self.songs = []
        self.state = {"liked": [], "volume": 0.8, "last": None}
        try:
            with open(STATE) as f:
                self.state.update(json.load(f))
        except (OSError, ValueError):
            pass

    def save(self):
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        tmp = STATE + ".tmp"
        with open(tmp, "w") as f:
            json.dump(self.state, f)
        os.replace(tmp, STATE)

    def scan(self):
        found = []
        for d, dirs, files in os.walk(self.root):
            dirs[:] = sorted(x for x in dirs if not x.startswith("."))
            for name in sorted(files):
                if name.lower().endswith(EXTS):
                    found.append(read_tags(os.path.join(d, name)))
        self.songs = sorted(found, key=lambda s: (s["artist"].lower(), s["album"].lower(), s["track"], s["title"].lower()))
        return self.songs

    def albums(self):
        """[(album, artist, [songs])] A to Z."""
        out = {}
        for s in self.songs:
            out.setdefault((s["album"], s["artist"]), []).append(s)
        return [(a, ar, sorted(v, key=lambda s: (s["track"], s["title"]))) for (a, ar), v in
                sorted(out.items(), key=lambda kv: (kv[0][0].lower(), kv[0][1].lower()))]

    def artists(self):
        out = {}
        for s in self.songs:
            out.setdefault(s["artist"], []).append(s)
        return sorted(out.items(), key=lambda kv: kv[0].lower())

    # playlists: ~/Music/Playlists/*.m3u, plus "Liked songs"
    def playlist_dir(self):
        return os.path.join(self.root, "Playlists")

    def playlists(self):
        d = self.playlist_dir()
        names = sorted(f[:-4] for f in os.listdir(d) if f.endswith(".m3u")) if os.path.isdir(d) else []
        return names

    def playlist(self, name):
        if name == "Liked songs":
            liked = set(self.state["liked"])
            return [s for s in self.songs if s["path"] in liked]
        by_path = {s["path"]: s for s in self.songs}
        out = []
        try:
            for line in open(os.path.join(self.playlist_dir(), name + ".m3u")):
                p = line.strip()
                if p and not p.startswith("#"):
                    p = p if os.path.isabs(p) else os.path.join(self.playlist_dir(), p)
                    if p in by_path:
                        out.append(by_path[p])
        except OSError:
            pass
        return out

    def add_to_playlist(self, name, song):
        os.makedirs(self.playlist_dir(), exist_ok=True)
        path = os.path.join(self.playlist_dir(), name + ".m3u")
        new = not os.path.exists(path)
        with open(path, "a") as f:
            if new:
                f.write("#EXTM3U\n")
            f.write(song["path"] + "\n")

    def like(self, song, on=None):
        liked = self.state["liked"]
        on = (song["path"] not in liked) if on is None else on
        if on and song["path"] not in liked:
            liked.append(song["path"])
        elif not on and song["path"] in liked:
            liked.remove(song["path"])
        self.save()
        return on


def bands(samples, n=24):
    """Bar heights 0..1 from mono samples (-1..1): a small DFT over log-spaced frequencies."""
    m = len(samples)
    if m < 16:
        return [0.0] * n
    step = max(1, m // 256)
    x = samples[::step][:256]
    m = len(x)
    win = [0.5 - 0.5 * math.cos(2 * math.pi * i / (m - 1)) for i in range(m)]
    xs = [a * w for a, w in zip(x, win)]
    out = []
    for b in range(n):
        k = 1 + int((m / 2 - 2) * (b / (n - 1)) ** 2)            # low notes get more bars
        re_ = sum(v * math.cos(2 * math.pi * k * i / m) for i, v in enumerate(xs))
        im_ = sum(v * math.sin(2 * math.pi * k * i / m) for i, v in enumerate(xs))
        mag = math.sqrt(re_ * re_ + im_ * im_) / (m / 4)
        out.append(min(1.0, math.log10(1 + 9 * mag)))
    return out


def fmt_time(s):
    s = max(0, int(s))
    return f"{s // 60}:{s % 60:02d}"
