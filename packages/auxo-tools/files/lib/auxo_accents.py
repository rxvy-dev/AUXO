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


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ansi(h):
    r, g, b = hex_to_rgb(h)
    return f"\033[38;2;{r};{g};{b}m"
