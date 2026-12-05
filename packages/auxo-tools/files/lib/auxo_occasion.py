"""Birthdays and holidays: on the day, Axo says so, the desktop dresses up, and you get a gift.

Your birthday lives in ~/.config/auxo/me.json ({"birthday": "MM-DD"}); set it with
`auxo-tweak birthday 07-14`, in Auxo Settings, or in the installer. `auxo-occasion check` runs when
the Auxo Shell starts and at midnight: it puts up the day's pixel scene (and puts yours back the
day after), and Axo says hello once a day. `auxo-tweak occasions off` turns all of it off.
"""
import datetime
import json
import os

STATE = ".local/state/auxo/occasion.json"
ME = ".config/auxo/me.json"
WALLDIR = "/usr/share/wallpapers"

# key: (title, Axo's message, the gift, confetti on the first hello)
OCCASIONS = {
    "birthday": ("Happy birthday{name}!", "Have a great day. The desktop is celebrating with you.",
                 "Your gift: a birthday wallpaper with your name on it, in Pictures/Wallpapers.", True),
    "newyear": ("Happy New Year!", "{year}, here we go. Fireworks all day on your desktop.",
                "Your gift: a {year} wallpaper to keep, in Pictures/Wallpapers.", True),
    "valentine": ("Happy Valentine's Day!", "Hearts in the sky today. Be nice to someone (and your PC).",
                  "", False),
    "aprilfools": ("Happy April Fools' Day!", "I was going to switch your desktop to Windows 95. I didn't. Probably.",
                   "", False),
    "piday": ("Happy Pi Day!", "3.14159265358979… type = pi in the command center for the rest.", "", False),
    "halloween": ("Happy Halloween!", "Bats over the moon and pumpkins on the hills. Spooky.", "", False),
    "christmas": ("Merry Christmas!", "Snow on the peak and lights on the trees.",
                  "Your gift: a winter wallpaper to keep, in Pictures/Wallpapers.", True),
}
# the scene each day wears (auxo-occasion-KEY.png); the rest only get Axo's hello
SCENES = {"birthday", "newyear", "valentine", "halloween", "christmas"}


def occasion(day, birthday=""):
    """Which occasion `day` (a date) is, or None. The birthday wins over everything else."""
    md = day.strftime("%m-%d")
    if birthday and md == birthday:
        return "birthday"
    if md in ("12-31", "01-01"):
        return "newyear"
    if md == "02-14":
        return "valentine"
    if md == "03-14":
        return "piday"
    if md == "04-01":
        return "aprilfools"
    if "10-25" <= md <= "10-31":
        return "halloween"
    if "12-20" <= md <= "12-26":
        return "christmas"
    return None


def valid_birthday(text):
    """'07-14', '7/14', '14.07'? We take MM-DD (or M/D); returns 'MM-DD' or raises ValueError."""
    t = text.strip().replace("/", "-")
    m, d = (int(x) for x in t.split("-"))
    datetime.date(2000, m, d)                           # 2000: a leap year, so 02-29 is fine
    return f"{m:02d}-{d:02d}"


def load_me(home):
    try:
        return json.load(open(os.path.join(home, ME)))
    except (OSError, ValueError):
        return {}


def save_me(home, me):
    path = os.path.join(home, ME)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(me, f, indent=2)


def load_state(home):
    try:
        return json.load(open(os.path.join(home, STATE)))
    except (OSError, ValueError):
        return {}


def save_state(home, st):
    path = os.path.join(home, STATE)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(st, f, indent=2)


def first_name(user_info=None):
    """The first word of your full name (from the account), or ''."""
    try:
        import pwd
        g = (user_info or pwd.getpwuid(os.getuid())).pw_gecos.split(",")[0].strip()
        return g.split()[0] if g else ""
    except (KeyError, IndexError, ImportError):
        return ""


def message(key, name="", year=None):
    title, text, gift, confetti = OCCASIONS[key]
    year = year or datetime.date.today().year
    if key == "newyear" and datetime.date.today().month == 12:
        year += 1
    return (title.format(name=f", {name}" if name else ""), text.format(year=year),
            gift.format(year=year), confetti)


def plan(day, birthday, state, wallpaper_now, enabled=True):
    """What to do today, without doing it (so it's testable). Returns a dict:
       wallpaper: a path to put up, or None; restore: the wallpaper to put back, or None;
       hello: the occasion to greet (once a day), or None; state: the new state."""
    st = dict(state)
    today = day.isoformat()
    key = occasion(day, birthday) if enabled else None
    out = {"wallpaper": None, "restore": None, "hello": None, "key": key}
    dressed = st.get("dressed")                       # {"key":…, "date":…, "previous": wallpaper}
    if dressed and (dressed.get("key") != key or not key):
        # the day is over (or occasions were turned off): put your wallpaper back,
        # unless you changed it yourself in the meantime
        if wallpaper_now == dressed.get("wallpaper"):
            out["restore"] = dressed.get("previous")
        st.pop("dressed", None)
    if key in SCENES and not st.get("dressed"):
        scene = f"{WALLDIR}/auxo-occasion-{key}.png"
        out["wallpaper"] = scene
        st["dressed"] = {"key": key, "date": today, "wallpaper": scene, "previous": wallpaper_now}
    if key and st.get("greeted") != today:
        out["hello"] = key
        st["greeted"] = today
    out["state"] = st
    return out
