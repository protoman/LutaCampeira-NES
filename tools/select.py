#!/usr/bin/env python3
"""art/player_select.png and the bosses' art/backgrounds/villains.png -> the selection screen (MMC5 extended attributes, 16 KB of tiles).
The mockup's art pixel is 6x6, so portraits are taken at exactly 1/6."""
import itertools
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw

FIRST_BANK = 44                  # 4 KB tile banks 44..47
CARD_W, CARD_H = 58, 46
# three rows: eight fighters, then the three bosses, further apart for their longer names
CARDS_XY = [(x, y) for y in (50, 102) for x in (3, 67, 131, 195)] + [(x, 154) for x in (19, 99, 179)]

# 5x7 letters for the names and hints
FONT = {k: v.split() for k, v in {
 "A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 11110 10001 10001 10001 11110",
 "C": "01110 10001 10000 10000 10000 10001 01110", "E": "11111 10000 10000 11110 10000 10000 11111",
 "F": "11111 10000 10000 11110 10000 10000 10000", "R": "11110 10001 10001 11110 10100 10010 10001",
 "D": "11110 10001 10001 10001 10001 10001 11110", "P": "11110 10001 10001 11110 10000 10000 10000",
 "G": "01110 10001 10000 10111 10001 10001 01110", "H": "10001 10001 10001 11111 10001 10001 10001",
 "I": "11111 00100 00100 00100 00100 00100 11111", "J": "00111 00010 00010 00010 00010 10010 01100",
 "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
 "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10101 10011 10001 10001",
 "O": "01110 10001 10001 10001 10001 10001 01110", "S": "01111 10000 10000 01110 00001 00001 11110",
 "T": "11111 00100 00100 00100 00100 00100 00100", "U": "10001 10001 10001 10001 10001 10001 01110",
 "W": "10001 10001 10001 10101 10101 11011 10001", "Y": "10001 10001 01010 00100 00100 00100 00100",
 "?": "01110 10001 00001 00010 00100 00000 00100",
 "X": "10001 01010 00100 00100 00100 01010 10001", "-": "00000 00000 00000 01110 00000 00000 00000"}.items()}
# accented letters: the plain one, and two dots rows above it
ACCENTS = {"É": ("E", [(3, -2), (2, -1)]), "Ô": ("O", [(2, -2), (1, -1), (3, -1)])}

def text(d, x, y, s, fill):
    for ch in s:
        base, marks = ACCENTS.get(ch, (ch, []))
        for dx, dy in marks:
            d.point((x + dx, y + dy), fill=fill)
        for row, bits in enumerate(FONT.get(base, [])):
            for col, bit in enumerate(bits):
                if bit == "1":
                    d.point((x + col, y + row), fill=fill)
        x += 6 if ch != " " else 4

def width(s):
    return sum(6 if c != " " else 4 for c in s) - 1

src = Image.open("art/player_select.png").convert("RGB")
# the mockup's own "1P" badge: the cursor is drawn by the game
ImageDraw.Draw(src).rectangle([68, 130, 183, 197], fill=src.getpixel((300, 160)))
screen = Image.new("RGB", (256, 240))
d = ImageDraw.Draw(screen)
screen.paste(src.crop((24, 18, 1492, 112)).resize((248, 24), Image.NEAREST), (4, 16))

SX, SY = (74, 431, 788, 1150), (150, 538)          # card interiors in the mockup
cards = [("TAEKWON", (SX[0], SY[0])), ("MANÉ", (SX[1], SY[0])), ("BUDDY", (SX[2], SY[0])),
         ("HINA", (SX[3], SY[0])), ("RODRIGO", (SX[0], SY[1])), ("HUANG", (SX[1], SY[1])),
         ("XANGÔ", (SX[2], SY[1])), ("POTIRA", (SX[3], SY[1]))]
villains = Image.open("art/backgrounds/villains.png").convert("RGB")
cards += [("SLEEPY-D", (48, 340)), ("MOSCA", (563, 340)), ("PUTON", (1057, 340))]
FACE_H = CARD_H - 15
for i, (name, (sx, sy)) in enumerate(cards):
    x, y = CARDS_XY[i]
    d.rectangle([x, y, x + CARD_W - 1, y + CARD_H - 1], fill=(188, 188, 188))
    face = src.crop((sx, sy, sx + 324, sy + 210))
    if name == "HUANG":         # in the mockup she is where Rodrigo sits in the game
        face = src.crop((SX[0], SY[1], SX[0] + 324, SY[1] + 210))
    if name == "RODRIGO":       # the new mockup has no card for the gaucho: keep the earlier portrait
        face = Image.open("art/portraits/gaucho.png").convert("RGB")
        face = face.crop((0, 0, face.width, round(face.width * FACE_H / 54)))
    if i >= 8:
        face = villains.crop((sx, sy, sx + 430, sy + 247))
    face = face.resize((54, FACE_H), Image.NEAREST)
    screen.paste(face, (x + 2, y + 2))
    half = max(CARD_W - 4, width(name) + 4) // 2       # a long name runs past its card
    mid = x + CARD_W // 2
    d.rectangle([mid - half, y + CARD_H - 13, mid + half - 1, y + CARD_H - 3], fill=(0, 0, 0))
    text(d, x + (CARD_W - width(name)) // 2, y + CARD_H - 11, name, (252, 252, 252))

for x, letter, label, colour in ((64, "A", "SELECT", (216, 40, 0)), (144, "B", "ALT - BACK", (240, 188, 60))):
    d.ellipse([x, 208, x + 12, 220], fill=colour)
    text(d, x + 4, 211, letter, (252, 252, 252))
    text(d, x + 18, 211, label, (252, 252, 252))

NES = {0x01:(36,24,140),0x02:(0,0,168),0x11:(0,112,236),0x12:(32,56,236),0x21:(60,188,252),
       0x05:(168,0,16),0x16:(216,40,0),0x26:(252,116,96),0x07:(124,8,0),0x17:(200,76,12),
       0x27:(252,152,56),0x37:(252,216,168),0x36:(252,188,176),0x18:(136,112,0),0x28:(240,188,60),
       0x38:(252,228,160),0x0A:(0,80,0),0x1A:(0,168,0),0x2A:(76,220,72),0x00:(116,116,116),
       0x10:(188,188,188),0x30:(252,252,252)}
codes = list(NES)
def dist(px, c):
    e = px - np.array(c, float)
    return 2 * e[..., 0]**2 + 4 * e[..., 1]**2 + 3 * e[..., 2]**2

pix = np.array(screen, float).reshape(30, 8, 32, 8, 3).swapaxes(1, 2).reshape(960, 64, 3)
black = dist(pix, (0, 0, 0))                                   # 960 x 64
err = np.stack([dist(pix, NES[c]) for c in codes])             # colours x 960 x 64
triples = list(itertools.combinations(range(len(codes)), 3))

def best_palette(members):
    e, k = err[:, members].reshape(len(codes), -1), black[members].ravel()
    u, weight = np.unique(np.vstack([e, k]).T, axis=0, return_counts=True)
    e, k = u[:, :-1].T.astype(np.float32), u[:, -1].astype(np.float32)
    weight = weight.astype(np.float32)
    scores = [np.minimum(np.minimum(e[a], e[b]), np.minimum(e[c], k)) @ weight for a, b, c in triples]
    return triples[int(np.argmin(scores))]

def cost(pal):                                                 # per tile
    return np.minimum(err[list(pal)].min(axis=0), black).sum(axis=1)

def index(*c):
    return tuple(codes.index(v) for v in c)

# start from title, skin, green and blue-grey, then refine
# (the last one stays grey, for the cards of the fighters already beaten)
pals = [index(0x16, 0x28, 0x30), index(0x07, 0x27, 0x11), index(0x1A, 0x27, 0x11), index(0x00, 0x10, 0x30)]
for _ in range(8):
    costs = np.stack([cost(p) for p in pals])
    owner = costs.argmin(axis=0)
    new = [best_palette(np.where(owner == k)[0]) if (owner == k).any() else pals[k] for k in range(3)] + [pals[3]]
    if new == pals:
        break
    pals = new
owner = np.stack([cost(p) for p in pals]).argmin(axis=0)

tiles, nt, ex = {}, bytearray(), bytearray()
out = np.zeros((960, 64, 3), np.uint8)
for t in range(960):
    pal = pals[owner[t]]
    choices = np.stack([black[t]] + [err[c, t] for c in pal])
    idx = choices.argmin(axis=0)
    rgb = np.array([(0, 0, 0)] + [NES[codes[c]] for c in pal], np.uint8)
    out[t] = rgb[idx]
    lo = bytes(sum((int(idx[r * 8 + c]) & 1) << (7 - c) for c in range(8)) for r in range(8))
    hi = bytes(sum((int(idx[r * 8 + c]) >> 1) << (7 - c) for c in range(8)) for r in range(8))
    n = tiles.setdefault(lo + hi, len(tiles))
    nt.append(n & 255)
    ex.append(int(owner[t]) << 6 | FIRST_BANK + (n >> 8))
# each card again in grey: 8 columns, row by row, the tiles then their attributes
CARD_AT = [(6, x) for x in (0, 8, 16, 24)] + [(12, x) for x in (0, 8, 16, 24)] + [(19, x) for x in (2, 12, 22)]
grey_data = []
for card, (top, left) in enumerate(CARD_AT):
    bytes_of = []
    for row in range(top, top + (7 if 4 <= card < 8 else 6)):
        names, attributes = [], []
        for t in range(row * 32 + left, row * 32 + left + 8):
            light = out[t].astype(float) @ (.3, .6, .1)
            idx = np.digitize(light, (40, 100, 190))
            lo = bytes(sum((int(idx[r * 8 + c]) & 1) << (7 - c) for c in range(8)) for r in range(8))
            hi = bytes(sum((int(idx[r * 8 + c]) >> 1) << (7 - c) for c in range(8)) for r in range(8))
            n = tiles.setdefault(lo + hi, len(tiles))
            names.append(n & 255)
            attributes.append(3 << 6 | FIRST_BANK + (n >> 8))
        bytes_of += names + attributes
    grey_data.append(bytes_of)
assert len(tiles) <= 1024, "selection screen has too many tiles"
Path("build/select_grey.inc").write_text(
    "".join(f"grey{i}:\n" + "".join("  .byte " + ",".join(map(str, d[j:j + 16])) + "\n" for j in range(0, len(d), 16))
            for i, d in enumerate(grey_data))
    + "grey_lo: .lobytes " + ",".join(f"grey{i}" for i in range(11)) + "\n"
    + "grey_hi: .hibytes " + ",".join(f"grey{i}" for i in range(11)) + "\n")

Path("build/select_chr.bin").write_bytes(b"".join(tiles).ljust(16384, b"\0"))
Path("build/select_nt.bin").write_bytes(nt + bytes(64))
Path("build/select_ex.bin").write_bytes(ex + bytes(64))
colours = [c for p in pals for c in [0x0F] + [codes[i] for i in p]]
Path("build/select.inc").write_text("select_pal: .byte " + ",".join(map(str, colours)) + "\n"
    + "".join(f"{label}: .byte " + ",".join(map(str, values)) + "\n" for label, values in (
        ("card_x", [x for x, _ in CARDS_XY]), ("card_y", [y for _, y in CARDS_XY]),
        # where each direction of the pad takes the cursor from each card
        ("card_to_left", [3, 0, 1, 2, 7, 4, 5, 6, 10, 8, 9]), ("card_to_right", [1, 2, 3, 0, 5, 6, 7, 4, 9, 10, 8]),
        ("card_to_up", [8, 9, 9, 10, 0, 1, 2, 3, 4, 5, 7]), ("card_to_down", [4, 5, 6, 7, 8, 9, 9, 10, 0, 1, 3])))
    + f"CARD_BOTTOM = {CARD_H - 14}\n")
preview = Image.fromarray(out.reshape(30, 32, 8, 8, 3).swapaxes(1, 2).reshape(240, 256, 3))
preview.resize((768, 720), Image.NEAREST).save("art/player_select_preview.png")
print(f"{len(tiles)} selection screen tiles")
