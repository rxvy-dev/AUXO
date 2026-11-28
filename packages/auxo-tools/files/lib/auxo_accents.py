"""Auxo accent palette — shared by the installer, auxo-tweak, auxo-fetch and the asset generator."""

# name: (primary, secondary-for-gradients)
ACCENTS = {
    "blood": ("#e11d2e", "#ff5a3c"),      # AUXO 5.0's signature red
    "violet": ("#a78bfa", "#22d3ee"),
    "cyan": ("#22d3ee", "#818cf8"),
    "emerald": ("#34d399", "#a3e635"),
    "amber": ("#fbbf24", "#fb7185"),
    "rose": ("#fb7185", "#c084fc"),
    "blue": ("#60a5fa", "#34d399"),
    "mono": ("#e5e7eb", "#9ca3af"),
    "toxic": ("#a3e635", "#22c55e"),
    "ember": ("#fb923c", "#e11d2e"),
    "sakura": ("#f9a8d4", "#c084fc"),
    "gold": ("#facc15", "#f97316"),
    "ice": ("#bae6fd", "#93c5fd"),
}

DEFAULT = "blood"

# AUXO 5: every accent has its own pixel-art scene (a "mood"), like Bloodmoon is blood's.
# accent: (mood name, title, one line). Wallpapers: /usr/share/wallpapers/auxo-mood-NAME.png
# (Bloodmoon keeps its own file name, auxo-bloodmoon.png). Made by branding/gen-bloodmoon.py --moods.
SCENES = {
    "blood": ("bloodmoon", "Bloodmoon", "a blood-red moon over the Auxo peak"),
    "violet": ("void", "Void", "a violet moon in an empty sky"),
    "cyan": ("abyss", "Abyss", "a cold cyan glow over dark water-blue ridges"),
    "emerald": ("verdant", "Verdant", "an emerald moon over green hills"),
    "amber": ("dusk", "Dusk", "a low amber moon at the end of the day"),
    "rose": ("rosefall", "Rosefall", "a rose moon and pink haze"),
    "blue": ("tide", "Tide", "a deep blue moon, still as the sea"),
    "mono": ("eclipse", "Eclipse", "black and white, a silver moon"),
    "toxic": ("toxic", "Toxic", "an acid-green moon over poisoned peaks"),
    "ember": ("ember", "Ember", "a burning orange moon"),
    "sakura": ("sakura", "Sakura", "a soft pink moon in spring"),
    "gold": ("harvest", "Harvest", "a huge golden harvest moon"),
    "ice": ("frost", "Frost", "a pale ice moon over frozen ridges"),
}


def scene_file(accent):
    mood = SCENES.get(accent, SCENES[DEFAULT])[0]
    return "auxo-bloodmoon.png" if mood == "bloodmoon" else f"auxo-mood-{mood}.png"


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ansi(h):
    r, g, b = hex_to_rgb(h)
    return f"\033[38;2;{r};{g};{b}m"
