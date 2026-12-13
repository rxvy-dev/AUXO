#!/usr/bin/env python3
"""Rebuild TablerIcons-Auxo.ttf: just the Tabler Icons (MIT, tabler.io) the shell's rounded look uses.

    python3 branding/gen-tabler-subset.py PATH/TO/tabler-icons-outline.ttf

The glyphs are every codepoint in Icons.qml's `line` map (Tabler 3.31, the outline font). Add an icon there
(the codepoint is in tabler-icons.css, `.ti-NAME:before`), then run this.
"""
import os
import re
import sys

from fontTools import subset
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHELL = os.path.join(HERE, "packages/auxo-tools/files/share/auxo/shell/Icons.qml")
OUT = os.path.join(HERE, "packages/auxo-tools/files/share/fonts/auxo/TablerIcons-Auxo.ttf")


def codepoints():
    with open(SHELL, encoding="utf-8") as f:
        src = f.read()
    block = src[src.index("readonly property var line: ({"):]
    block = block[:block.index("})")]
    return sorted({int(h, 16) for h in re.findall(r'"\\u([0-9a-fA-F]{4})"', block)})


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    cps = codepoints()
    opts = subset.Options()
    opts.hinting = False
    opts.layout_features = []
    opts.name_IDs = ["*"]
    opts.notdef_outline = True
    font = TTFont(sys.argv[1])
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=cps)
    sub.subset(font)
    font.save(OUT)
    print(f"{OUT}: {len(cps)} icons")


if __name__ == "__main__":
    main()
