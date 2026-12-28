#!/usr/bin/env python3
"""The game over screen: every fighter's portrait at 112x72, facing left, one 4 KB tile bank
each, plus their colours, the greys they turn into and the countdown's big digits.
Uses the selection screen's art."""
import itertools
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from boldfont import BOLD

exec(Path("tools/hudfont.py").read_text().split("chr_data = bytearray()")[0].replace("from boldfont import BOLD", ""))

FIRST_BANK = 53                     # 4 KB tile banks 53..63, one a fighter
WIDE, HIGH = 14, 9                  # the portrait, in tiles
NES = {0x01:(36,24,140),0x02:(0,0,168),0x11:(0,112,236),0x12:(32,56,236),0x21:(60,188,252),
       0x05:(168,0,16),0x16:(216,40,0),0x26:(252,116,96),0x07:(124,8,0),0x17:(200,76,12),
       0x27:(252,152,56),0x37:(252,216,168),0x36:(252,188,176),0x18:(136,112,0),0x28:(240,188,60),
       0x38:(252,228,160),0x0A:(0,80,0),0x1A:(0,168,0),0x2A:(76,220,72),0x00:(116,116,116),
       0x10:(188,188,188),0x30:(252,252,252)}
codes = list(NES)

mock = Image.open("art/player_select.png").convert("RGB")
villains = Image.open("art/backgrounds/villains.png").convert("RGB")
# the mockup's own "1P" badge is not part of the portrait
ImageDraw.Draw(mock).rectangle([68, 130, 183, 197], fill=mock.getpixel((300, 160)))
SX, SY = (74, 431, 788, 1150), (150, 538)


def card(x, y):
    return mock.crop((x + 8, y + 6, x + 316, y + 204))     # inside the card's border


def boss(x):                        # their pictures are wider: cut the sides
    return villains.crop((x + 23, 340, x + 23 + 384, 340 + 247))


def rodrigo():
    face = Image.open("art/portraits/gaucho.png").convert("RGB")
    wide = min(face.width, round(face.height * WIDE / HIGH))
    left = (face.width - wide) // 2
    return face.crop((left, 0, left + wide, round(wide * HIGH / WIDE)))


# in the order of the characters
FACES = [card(SX[0], SY[0]), rodrigo(), card(SX[3], SY[0]), card(SX[2], SY[1]), card(SX[3], SY[1]),
         card(SX[2], SY[0]), card(SX[0], SY[1]), card(SX[1], SY[0]), boss(48), boss(563), boss(1057)]
# which of them look to the right in the art, and so are mirrored
MIRROR = [True, True, True, True, True, True, True, True, True, True, True]


def dist(px, c):
    e = px - np.array(c, float)
    return 2 * e[..., 0]**2 + 4 * e[..., 1]**2 + 3 * e[..., 2]**2


TRIPLES = np.array(list(itertools.combinations(range(len(codes)), 3)))


def best(err, black):
    e, k = err.reshape(len(codes), -1), black.ravel()
    scores = [np.minimum(np.minimum(e[a], e[b]), np.minimum(e[c], k)).sum() for a, b, c in TRIPLES]
    return tuple(int(v) for v in TRIPLES[int(np.argmin(scores))])


def grey(code):
    r, g, b = NES[code]
    light = .3 * r + .6 * g + .1 * b
    return 0x00 if light < 100 else 0x10 if light < 190 else 0x30


def convert(face, mirror):
    """-> 4 KB of tiles, the palette of each, three palettes of three colours, the picture."""
    small = face.resize((WIDE * 4, HIGH * 4), Image.NEAREST)
    if mirror:
        small = small.transpose(Image.FLIP_LEFT_RIGHT)
    pix = np.array(small.resize((WIDE * 8, HIGH * 8), Image.NEAREST), float)
    pix = pix.reshape(HIGH, 8, WIDE, 8, 3).swapaxes(1, 2).reshape(WIDE * HIGH, 64, 3)
    black = dist(pix, (0, 0, 0))
    err = np.stack([dist(pix, NES[c]) for c in codes])
    # start from the tiles split by brightness, then refine
    order = np.argsort(pix.mean(axis=(1, 2)))
    pals = [best(err[:, part], black[part]) for part in np.array_split(order, 3)]
    for _ in range(6):
        costs = np.stack([np.minimum(err[list(p)].min(axis=0), black).sum(axis=1) for p in pals])
        owner = costs.argmin(axis=0)
        new = [best(err[:, owner == k], black[owner == k]) if (owner == k).any() else pals[k] for k in range(3)]
        if new == pals:
            break
        pals = new
    owner = np.stack([np.minimum(err[list(p)].min(axis=0), black).sum(axis=1) for p in pals]).argmin(axis=0)
    chr_data = bytearray()
    for i in range(16):             # the digits are made of these: a bit for each quarter lit
        rows = bytes(([0, 0xF0, 0x0F, 0xFF][i >> (2 * (r // 4)) & 3]) for r in range(8))
        chr_data += rows + rows
    shown = np.zeros((WIDE * HIGH, 64, 3), np.uint8)
    for t in range(WIDE * HIGH):
        pal = pals[owner[t]]
        idx = np.stack([black[t]] + [err[c, t] for c in pal]).argmin(axis=0)
        shown[t] = np.array([(0, 0, 0)] + [NES[codes[c]] for c in pal], np.uint8)[idx]
        for bit in (0, 1):
            chr_data += bytes(sum((int(idx[r * 8 + c]) >> bit & 1) << (7 - c) for c in range(8)) for r in range(8))
    picture = shown.reshape(HIGH, WIDE, 8, 8, 3).swapaxes(1, 2).reshape(HIGH * 8, WIDE * 8, 3)
    return bytes(chr_data).ljust(4096, b"\0"), owner, [codes[c] for p in pals for c in p], Image.fromarray(picture)


def digit(n):
    """4x4 tile numbers: the font's 8x8 letter, every pixel four times as large."""
    rows = [int(r, 2) for r in BOLD[str(n)]]
    rows += [0] * (8 - len(rows))
    lit = lambda x, y: rows[y] >> (7 - x) & 1
    return [lit(x, y) | lit(x + 1, y) << 1 | lit(x, y + 1) << 2 | lit(x + 1, y + 1) << 3
            for y in range(0, 8, 2) for x in range(0, 8, 2)]


def table(label, values):
    values = list(values)
    return "".join((f"{label}:\n" if i == 0 else "") + "  .byte " + ",".join(map(str, values[i:i + 24])) + "\n"
                   for i in range(0, len(values), 24))


if __name__ == "__main__":
    done = [convert(f, m) for f, m in zip(FACES, MIRROR)]
    Path("build/over_chr.bin").write_bytes(b"".join(d[0] for d in done))
    n = len(done)
    out = f"OVER_BANK = {FIRST_BANK}\n"
    out += table("over_ex", (int(o) << 6 | FIRST_BANK + c for c, d in enumerate(done) for o in d[1]))
    out += table("over_pal", (v for d in done for v in d[2]))
    out += table("over_grey", (grey(v) for d in done for v in d[2]))
    out += table("over_digits", (v for i in range(10) for v in digit(i)))
    text = "PRESS START TO CONTINUE"
    out += table("over_text", (CHARS.index(c) for c in text)) + f"OVER_TEXT = {len(text)}\n"
    out += "over_lo: .lobytes " + ",".join(f"over_ex+{c * WIDE * HIGH}" for c in range(n)) + "\n"
    out += "over_hi: .hibytes " + ",".join(f"over_ex+{c * WIDE * HIGH}" for c in range(n)) + "\n"
    Path("build/over.inc").write_text(out)

    sheet = Image.new("RGB", (6 * 232, 2 * 152), (60, 0, 60))
    for i, d in enumerate(done):
        sheet.paste(d[3].resize((224, 144), Image.NEAREST), (i % 6 * 232, i // 6 * 152))
    sheet.save("art/gameover_preview.png")
