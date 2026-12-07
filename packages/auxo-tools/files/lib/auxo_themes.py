"""Auxo's theme gallery (5.8): whole looks in one click — accent, wallpaper, light or dark, corners,
blur, icons and the shell style together. Built in: nothing is downloaded.

  THEMES: key → (name, description, accent, wallpaper file, look settings)
"""
WALLS = "/usr/share/wallpapers"
THEMES = {
    "summit": ("Summit", "Red sky, the Auxo peak, Axo on top. The Auxo look.", "blood", "auxo-axo-summit.png",
               {"mode": "dark", "colors": "accent", "gaps": "8", "rounding": "12", "blur": "on", "transparency": "on",
                "shell": "rounded", "icons": "papirus"}),
    "aurora": ("Aurora", "Northern lights, cool cyan, frosted glass", "cyan", "auxo-aurora.jpg",
               {"mode": "dark", "colors": "wallpaper", "gaps": "12", "rounding": "18", "border": "1", "blur": "on",
                "transparency": "on", "shell": "rounded"}),
    "stargazing": ("Stargazing", "Axo and his cat under a big moon", "violet", "auxo-axo-stargazing.png",
                   {"mode": "dark", "colors": "accent", "gaps": "10", "rounding": "16", "blur": "on", "shell": "rounded"}),
    "campfire": ("Campfire", "Warm amber, roomy and cozy", "amber", "auxo-axo-campfire.png",
                 {"mode": "dark", "colors": "accent", "gaps": "16", "rounding": "22", "border": "2", "blur": "on",
                  "shell": "rounded"}),
    "rooftop": ("Rooftop", "Rain on a neon city", "rose", "auxo-axo-rooftop.png",
                {"mode": "dark", "colors": "accent", "gaps": "8", "rounding": "12", "blur": "on", "shell": "rounded"}),
    "slate": ("Slate", "Calm and grey, for work", "blue", "auxo-slate.jpg",
              {"mode": "dark", "colors": "accent", "gaps": "6", "rounding": "10", "border": "1", "blur": "off",
               "transparency": "off", "shell": "rounded", "icons": "mono"}),
    "paper": ("Paper", "Light, clean, quiet", "ember", "auxo-paper.jpg",
              {"mode": "light", "colors": "accent", "gaps": "8", "rounding": "12", "border": "1", "blur": "on",
               "shell": "rounded"}),
    "synthwave": ("Synthwave", "Neon pink and purple, sharp edges", "sakura", "auxo-synthwave.jpg",
                  {"mode": "dark", "colors": "wallpaper", "gaps": "6", "rounding": "4", "border": "2", "blur": "on",
                   "shell": "rounded", "icons": "mono"}),
    "frost": ("Frost", "Pale ice over frozen ridges", "ice", "auxo-mood-frost.png",
              {"mode": "dark", "colors": "wallpaper", "gaps": "10", "rounding": "14", "blur": "on", "shell": "rounded"}),
    "toxic": ("Toxic", "Acid green for gaming", "toxic", "auxo-mood-toxic.png",
              {"mode": "dark", "colors": "wallpaper", "gaps": "6", "rounding": "8", "border": "2", "blur": "on",
               "shell": "rounded"}),
    "pixel": ("Pixel classic", "Auxo 5.6: square menus, hard shadows, the pixel font", "blood", "auxo-bloodmoon.png",
              {"mode": "dark", "colors": "wallpaper", "gaps": "8", "rounding": "0", "border": "2", "blur": "off",
               "shell": "pixel", "ui_font": "Pixelify Sans"}),
    "eclipse": ("Eclipse", "Black and white, nothing else", "mono", "auxo-mood-eclipse.png",
                {"mode": "dark", "colors": "accent", "gaps": "8", "rounding": "12", "blur": "on", "shell": "rounded",
                 "icons": "mono"}),
}


def look_items(key):
    """The `auxo-tweak look set` items for a theme (wallpaper included)."""
    _n, _d, _acc, wall, look = THEMES[key]
    items = {**look, "wallpaper": f"{WALLS}/{wall}"}
    if items.get("shell") == "rounded" and "ui_font" not in items:
        items["ui_font"] = "Inter"
    return [f"{k}={v}" for k, v in items.items()]
