#!/usr/bin/env python3
"""Axo, the AUXO 5 helper bot: one drawing (axo-wave.svg), five moods made from it, as SVG + PNG.

  python3 branding/axo/gen-axo.py   → packages/auxo-tools/files/share/auxo/axo/axo-MOOD.{svg,png}
"""
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "../../packages/auxo-tools/files/share/auxo/axo")
BASE = open(os.path.join(HERE, "axo-wave.svg")).read()

EYES = '''  <g filter="url(#glow)">
    <rect x="192" y="182" width="34" height="50" rx="17" fill="url(#eye)"/>
    <rect x="286" y="182" width="34" height="50" rx="17" fill="url(#eye)"/>
  </g>
  <rect x="198" y="188" width="10" height="16" rx="5" fill="#fff" opacity="0.85"/>
  <rect x="292" y="188" width="10" height="16" rx="5" fill="#fff" opacity="0.85"/>'''
SMILE = '''<path d="M238 244 Q 256 258 274 244" fill="none" stroke="#ff5a3c" stroke-width="5" stroke-linecap="round" filter="url(#glow)"/>'''
WAVE = '''<path d="M396 296 q 10 -8 8 -22 M404 312 q 14 -2 20 -14" fill="none" stroke="#ff5a3c" stroke-width="4" stroke-linecap="round" opacity="0.8"/>'''
RIGHT_HAND = ('<ellipse cx="364" cy="318" rx="26" ry="24" fill="url(#shellBody)"/>',
              '<path d="M344 322 C 350 338, 378 338, 384 322"', '<ellipse cx="356" cy="308" rx="8" ry="5"',
              'transform="rotate(-25 356 308)"')
LOW_HAND = ('<ellipse cx="352" cy="352" rx="26" ry="24" fill="url(#shellBody)"/>',
            '<path d="M332 356 C 338 372, 366 372, 372 356"', '<ellipse cx="344" cy="342" rx="8" ry="5"',
            'transform="rotate(-25 344 342)"')
GLOW = 'filter="url(#glow)"'


def lower_hand(s):
    s = s.replace(WAVE, "")
    for a, b in zip(RIGHT_HAND, LOW_HAND):
        s = s.replace(a, b)
    return s


MOODS = {
    "wave": lambda s: s,
    "happy": lambda s: lower_hand(s).replace(EYES, f'''  <g {GLOW} fill="none" stroke="url(#eye)" stroke-width="11" stroke-linecap="round">
    <path d="M192 214 Q 209 186 226 214"/><path d="M286 214 Q 303 186 320 214"/>
  </g>''').replace(SMILE, f'<path d="M232 240 Q 256 266 280 240" fill="none" stroke="#ff5a3c" stroke-width="6" stroke-linecap="round" {GLOW}/>'),
    "sleepy": lambda s: lower_hand(s).replace(EYES, f'''  <g {GLOW} fill="none" stroke="url(#eye)" stroke-width="8" stroke-linecap="round">
    <path d="M192 206 Q 209 222 226 206"/><path d="M286 206 Q 303 222 320 206"/>
  </g>''').replace(SMILE, f'<path d="M248 248 Q 256 252 264 248" fill="none" stroke="#ff5a3c" stroke-width="4" stroke-linecap="round" {GLOW}/>'
                   ).replace("</svg>", f'''  <g fill="#ff8a7a" font-family="sans-serif" font-weight="700" {GLOW}>
    <text x="368" y="120" font-size="34">z</text><text x="398" y="88" font-size="26">z</text><text x="422" y="62" font-size="18">z</text>
  </g>
</svg>'''),
    "think": lambda s: lower_hand(s).replace(EYES, f'''  <g {GLOW}>
    <rect x="200" y="176" width="30" height="40" rx="15" fill="url(#eye)"/>
    <rect x="294" y="176" width="30" height="40" rx="15" fill="url(#eye)"/>
  </g>
  <rect x="208" y="180" width="9" height="12" rx="4.5" fill="#fff" opacity="0.85"/>
  <rect x="302" y="180" width="9" height="12" rx="4.5" fill="#fff" opacity="0.85"/>''').replace(SMILE,
        f'<path d="M244 248 L 270 244" fill="none" stroke="#ff5a3c" stroke-width="5" stroke-linecap="round" {GLOW}/>'
    ).replace("</svg>", f'''  <text x="388" y="110" font-family="sans-serif" font-weight="800" font-size="64" fill="#ff5a3c" {GLOW}>?</text>
</svg>'''),
    "oops": lambda s: lower_hand(s).replace(EYES, f'''  <g {GLOW} fill="none" stroke="url(#eye)" stroke-width="9" stroke-linecap="round" stroke-linejoin="round">
    <path d="M196 188 L 222 206 L 196 224"/><path d="M316 188 L 290 206 L 316 224"/>
  </g>''').replace(SMILE, f'<path d="M238 252 Q 256 238 274 252" fill="none" stroke="#ff5a3c" stroke-width="5" stroke-linecap="round" {GLOW}/>'
                   ).replace("</svg>", '''  <path d="M372 140 q 6 14 0 22 q -8 -8 0 -22 Z" fill="#7cc8ff" opacity="0.85"/>
</svg>'''),
}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for mood, fn in MOODS.items():
        svg = fn(BASE)
        assert mood == "wave" or svg != BASE, mood
        path = os.path.join(OUT, f"axo-{mood}.svg")
        open(path, "w").write(svg)
        subprocess.run(["rsvg-convert", "-w", "256", "-h", "256", path, "-o", path[:-4] + ".png"], check=True)
        print(mood)
