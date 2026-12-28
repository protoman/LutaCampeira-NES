#!/usr/bin/env python3
"""The VS screen: each fighter's portrait at 112x72 in both directions (the left one faces
right, the right one left), one 4 KB bank a fighter, after a bank of lettering. Takes the
game over screen's art. The tiles go in the last 12 banks of the sprite area ($5130 = 1)."""
import itertools
from pathlib import Path

import numpy as np
from PIL import Image

from gameover import CHARS, FACES, HIGH, NES, WIDE, TRIPLES, codes, dist, table
from boldfont import BOLD

FIRST_BANK = 52                     # 4 KB banks 52..63 past the 256 KB of backgrounds
BIG = 64                            # tiles 64..79 of the lettering: a bit for each quarter lit
NAMES = ["TAEKWON", "RODRIGO", "HINA", "XANGÔ", "POTIRA", "BUDDY", "HUANG", "MANÉ",
         "SLEEPY-D", "MOSCA", "PUTON"]          # in the order of the characters
WHITE = codes.index(0x30)
PAIRS = np.array([(a, b, WHITE) for a, b in itertools.combinations(range(len(codes)), 2)])


def best(err, black, choices):
    e, k = err.reshape(len(codes), -1), black.ravel()
    scores = [np.minimum(np.minimum(e[a], e[b]), np.minimum(e[c], k)).sum() for a, b, c in choices]
    return tuple(int(v) for v in choices[int(np.argmin(scores))])


def convert(face):
    """-> the pixels facing right and left, each tile's palette (0 or 1), the two palettes.
    Two palettes a side, not three; the first has white in it, for the names and the VS."""
    small = face.resize((WIDE * 4, HIGH * 4), Image.NEAREST)        # as it is: facing right
    pix = np.array(small.resize((WIDE * 8, HIGH * 8), Image.NEAREST), float)
    pix = pix.reshape(HIGH, 8, WIDE, 8, 3).swapaxes(1, 2).reshape(WIDE * HIGH, 64, 3)
    black = dist(pix, (0, 0, 0))
    err = np.stack([dist(pix, NES[c]) for c in codes])
    cost = lambda p: np.minimum(err[list(p)].min(axis=0), black).sum(axis=1)
    half = np.array_split(np.argsort(pix.mean(axis=(1, 2))), 2)
    sets = (PAIRS, TRIPLES)
    pals = [best(err[:, half[1 - k]], black[half[1 - k]], sets[k]) for k in (0, 1)]
    for _ in range(8):
        owner = np.stack([cost(p) for p in pals]).argmin(axis=0)
        new = [best(err[:, owner == k], black[owner == k], sets[k]) if (owner == k).any() else pals[k]
               for k in (0, 1)]
        if new == pals:
            break
        pals = new
    owner = np.stack([cost(p) for p in pals]).argmin(axis=0)
    idx = np.stack([np.stack([black[t]] + [err[c, t] for c in pals[owner[t]]]).argmin(axis=0)
                    for t in range(WIDE * HIGH)]).reshape(HIGH, WIDE, 8, 8)
    owner = owner.reshape(HIGH, WIDE)
    return (idx, owner), (idx[:, ::-1, :, ::-1], owner[:, ::-1]), pals


def tile(pixels):
    return b"".join(bytes(sum((int(pixels[r][c]) >> bit & 1) << (7 - c) for c in range(8)) for r in range(8))
                    for bit in (0, 1))


def big(ch):
    """A letter four times as large: 4x4 tile numbers."""
    rows = [int(r, 2) for r in BOLD[ch]]
    rows += [0] * (8 - len(rows))
    lit = lambda x, y: rows[y] >> (7 - x) & 1
    return [[BIG + (lit(x, y) | lit(x + 1, y) << 1 | lit(x, y + 1) << 2 | lit(x + 1, y + 1) << 3)
             for x in range(0, 8, 2)] for y in range(0, 8, 2)]


letters = bytearray(Path("build/hud_chr.bin").read_bytes())
for i in range(16):
    rows = bytes(([0, 0xF0, 0x0F, 0xFF][i >> (2 * (r // 4)) & 3]) for r in range(8))
    letters[(BIG + i) * 16:(BIG + i + 1) * 16] = rows + rows
assert len(CHARS) <= BIG

chr_data, ex_l, ex_r, pal, sheet = bytearray(letters), [], [], [], []
for c, face in enumerate(FACES):
    right, left, pals = convert(face)
    bank = FIRST_BANK + 1 + c
    data = b""
    for side, (idx, owner) in enumerate((right, left)):
        data += b"".join(tile(idx[y, x]) for y in range(HIGH) for x in range(WIDE))
        (ex_r if side else ex_l).extend(int(o + 2 * side) << 6 | bank for o in owner.ravel())
        rgb = np.array([[[(0, 0, 0)] + [NES[codes[i]] for i in pals[o]] for o in row] for row in owner], np.uint8)
        shown = np.stack([np.stack([rgb[y, x][idx[y, x]] for x in range(WIDE)]) for y in range(HIGH)])
        sheet.append(Image.fromarray(shown.swapaxes(1, 2).reshape(HIGH * 8, WIDE * 8, 3)))
    chr_data += data.ljust(4096, b"\0")
    pal.extend(codes[i] for p in pals for i in p)

assert not any(Path("build/sprites.bin").read_bytes()[FIRST_BANK * 4096:]), "the sprites reach the VS screen's banks"
Path("build/vs_chr.bin").write_bytes(bytes(chr_data))
out = f"VS_BANK = {FIRST_BANK}\n"
out += table("vs_ex_l", ex_l) + table("vs_ex_r", ex_r) + table("vs_pal", pal)
for side in "lr":
    for half, pick in (("lo", ".lobytes"), ("hi", ".hibytes")):
        out += f"vs_{side}_{half}: {pick} " + ",".join(f"vs_ex_{side}+{c * WIDE * HIGH}" for c in range(len(FACES))) + "\n"
out += table("vs_names", (CHARS.index(ch) for n in NAMES for ch in n.center(WIDE)))
out += table("vs_big", (t for row in zip(*(big(ch) for ch in "VS")) for part in row for t in part))
Path("build/vs.inc").write_text(out)

preview = Image.new("RGB", (4 * 232, 6 * 152), (60, 0, 60))
for i, p in enumerate(sheet):
    preview.paste(p.resize((224, 144), Image.NEAREST), (i % 4 * 232, i // 4 * 152))
preview.save("art/vs_preview.png")
