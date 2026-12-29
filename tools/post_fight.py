#!/usr/bin/env python3
"""art/post_fight.png portraits plus redrawn captions -> the four cards shown after a match.

Each card is 14x24 tiles, stored unshared and in order, so only its attribute bytes go to PRG."""
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw

FIRST_BANK, COLS, ROWS = 0, 14, 24          # 4 KB tile banks from 0, with $5130 = 2
CHR_BYTES = 131072

FONT = {k: v.split() for k, v in {
 "A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 11110 10001 10001 10001 11110",
 "C": "01110 10001 10000 10000 10000 10001 01110", "D": "11110 10001 10001 10001 10001 10001 11110", "E": "11111 10000 10000 11110 10000 10000 11111",
 "F": "11111 10000 10000 11110 10000 10000 10000", "G": "01110 10001 10000 10111 10001 10001 01110",
 "H": "10001 10001 10001 11111 10001 10001 10001", "I": "11111 00100 00100 00100 00100 00100 11111",
 "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
 "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10101 10011 10001 10001",
 "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
 "R": "11110 10001 10001 11110 10100 10010 10001", "S": "01111 10000 10000 01110 00001 00001 11110",
 "T": "11111 00100 00100 00100 00100 00100 00100", "U": "10001 10001 10001 10001 10001 10001 01110",
 "V": "10001 10001 10001 10001 10001 01010 00100", "W": "10001 10001 10001 10101 10101 11011 10001",
 "X": "10001 01010 00100 00100 00100 01010 10001", "Y": "10001 10001 01010 00100 00100 00100 00100",
 "-": "00000 00000 00000 01110 00000 00000 00000",
 "!": "00100 00100 00100 00100 00100 00000 00100", ".": "00000 00000 00000 00000 00000 00000 00100"}.items()}
FONT.update({"Ú": FONT["U"], "É": FONT["E"], "Ô": FONT["O"]})
# the mark above each accented letter, as blocks of the letter's own size
ACCENTS = {"Ú": [(3, -2), (2, -1)], "É": [(3, -2), (2, -1)], "Ô": [(2, -2), (1, -1), (3, -1)]}

def width(s, k):
    return (sum(6 if c != " " else 4 for c in s) - 1) * k

def text(d, y, s, k):
    x = (COLS * 8 - width(s, k)) // 2
    for ch in s:
        for row, bits in enumerate(FONT.get(ch, [])):
            for col, bit in enumerate(bits):
                if bit == "1":
                    d.rectangle([x + col * k, y + row * k, x + col * k + k - 1, y + row * k + k - 1], fill=(252, 252, 252))
        for col, row in ACCENTS.get(ch, []):
            d.rectangle([x + col * k, y + row * k, x + col * k + k - 1, y + row * k + k - 1], fill=(252, 252, 252))
        x += (6 if ch != " " else 4) * k

src = Image.open("art/post_fight.png").convert("RGB")
# portrait interiors in the mockup: Taekwon win, lose, Gaucho win, lose
BOXES = [(33, 354), (418, 729), (808, 1120), (1187, 1503)]
CAPTIONS = [("TAEKWON", "WINS!", ["YOU ARE THE", "CHAMPION!"]),
            ("TAEKWON", "LOSES...", ["BETTER LUCK", "NEXT TIME!"]),
            ("RODRIGO", "WINS!", ["VIVA O GAÚCHO!"]),
            ("RODRIGO", "LOSES...", ["VOLTE MAIS", "FORTE!"]),
            ] + [(n, v, l) for n in ("HINA", "XANGÔ", "POTIRA", "BUDDY", "HUANG")
                 for v, l in (("WINS!", ["YOU ARE THE", "CHAMPION!"]), ("LOSES...", ["BETTER LUCK", "NEXT TIME!"]))]
BOSSES = ["SLEEPY-D", "MOSCA", "PUTON"]
# art/bosses_win_loose_cards.png: the picture inside each frame, win then lose, in the same order.
# The sheet's own captions are not used.
BOSS_ART = [(76,22,463,330), (90,542,440,822), (585,22,945,330), (578,542,950,822),
            (1085,22,1455,330), (1085,542,1455,822)]
CAPTIONS += [("MANÉ", "WINS!", ["YOU ARE THE", "CHAMPION!"]), ("MANÉ", "LOSES...", ["BETTER LUCK", "NEXT TIME!"])]
MINE = [(18,99,250,376), (272,99,503,376)]    # Fighter, in win_loose_poses.png
# portraits in art/sprites/win_loose_poses.png, win then lose, in the same order
FACES = [(1040,99,1267,376), (1293,99,1515,376), (533,539,757,804), (782,539,1006,804),
         (1043,539,1267,804), (1293,539,1515,804)]
# art/wine_loose_trucker_spy.png, top row: the same order
NEW = [(33,33,367,440), (412,33,747,440), (793,33,1133,440), (1176,33,1510,440)]
CAPTIONS += [(n, v, l) for n in BOSSES
             for v, l in (("WINS!", ["YOU ARE THE", "CHAMPION!"]), ("LOSES...", ["BETTER LUCK", "NEXT TIME!"]))]
cards = []
for n, (name, verdict, lines) in enumerate(CAPTIONS):
    im = Image.new("RGB", (COLS * 8, ROWS * 8))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 111, 127], fill=(252, 252, 252))
    if name in BOSSES:
        face = Image.open("art/bosses_win_loose_cards.png").convert("RGB").crop(
            BOSS_ART[BOSSES.index(name) * 2 + (verdict != "WINS!")])
    elif name == "MANÉ":
        face = Image.open("art/sprites/win_loose_poses.png").convert("RGB").crop(MINE[n % 2])
    elif n < len(BOXES):
        x0, x1 = BOXES[n]
        face = src.crop((x0, 183, x1, 560))
    elif n >= len(BOXES) + len(FACES):
        face = Image.open("art/wine_loose_trucker_spy.png").convert("RGB").crop(NEW[n - len(BOXES) - len(FACES)])
    else:
        face = Image.open("art/sprites/win_loose_poses.png").convert("RGB").crop(FACES[n - len(BOXES)])
    # the boss pictures are wider than the others: keep their shape and continue the blue above them
    h = 63 if name not in BOSSES else round(54 * face.height / face.width)
    blue = (0, 112, 236)          # NES $11
    face = face.resize((54, h), Image.NEAREST).resize((108, h * 2), Image.NEAREST)
    if name in BOSSES:
        d.rectangle([2, 1, 109, 126], fill=blue)
    im.paste(face, (2, 127 - h * 2))
    d.rectangle([0, 132, 111, 191], outline=(252, 252, 252))
    text(d, 136, name, 2 if width(name, 2) <= 108 else 1)
    text(d, 152, verdict, 2)
    for i, line in enumerate(lines):
        text(d, 172 + i * 10 if len(lines) > 1 else 176, line, 1)
    cards.append(im)

NES = {0x01:(36,24,140),0x02:(0,0,168),0x11:(0,112,236),0x12:(32,56,236),0x21:(60,188,252),
       0x05:(168,0,16),0x16:(216,40,0),0x26:(252,116,96),0x07:(124,8,0),0x17:(200,76,12),
       0x27:(252,152,56),0x37:(252,216,168),0x36:(252,188,176),0x18:(136,112,0),0x28:(240,188,60),
       0x38:(252,228,160),0x0A:(0,80,0),0x1A:(0,168,0),0x2A:(76,220,72),0x00:(116,116,116),
       0x10:(188,188,188),0x30:(252,252,252)}
codes = list(NES)
def dist(px, c):
    e = px - np.array(c, float)
    return 2 * e[..., 0]**2 + 4 * e[..., 1]**2 + 3 * e[..., 2]**2

pix = np.concatenate([np.array(c, float).reshape(ROWS, 8, COLS, 8, 3).swapaxes(1, 2).reshape(-1, 64, 3) for c in cards])
black = dist(pix, (0, 0, 0))
err = np.stack([dist(pix, NES[c]) for c in codes])
def cost(pal):
    return np.minimum(err[list(pal)].min(axis=0), black).sum(axis=1)

def index(*c):
    return tuple(codes.index(v) for v in c)

# fixed, so that changing one card's picture leaves the colours of the others alone
pals = [index(0x11, 0x28, 0x1A), index(0x01, 0x17, 0x28), index(0x16, 0x27, 0x30), index(0x01, 0x11, 0x30)]
owner = np.stack([cost(p) for p in pals]).argmin(axis=0)

chr_data, ex = bytearray(), bytearray()
out = np.zeros((len(pix), 64, 3), np.uint8)
for t in range(len(pix)):
    pal = pals[owner[t]]
    idx = np.stack([black[t]] + [err[c, t] for c in pal]).argmin(axis=0)
    out[t] = np.array([(0, 0, 0)] + [NES[codes[c]] for c in pal], np.uint8)[idx]
    for bit in (1, 2):
        chr_data += bytes(sum(bool(idx[r * 8 + c] & bit) << (7 - c) for c in range(8)) for r in range(8))
    ex.append(int(owner[t]) << 6 | FIRST_BANK + (t >> 8))

size, count = COLS * ROWS, len(cards)
assert len(chr_data) <= 30 * 4096
# bank 30: the continue screen's big digits are made of these, a bit for each quarter lit
digits = bytearray()
for i in range(16):
    rows = bytes([0, 0xF0, 0x0F, 0xFF][i >> (2 * (r // 4)) & 3] for r in range(8))
    digits += rows + rows
chr_data = chr_data.ljust(30 * 4096, b"\0") + digits
Path("build/post_chr.bin").write_bytes(bytes(chr_data).ljust(CHR_BYTES, b"\0"))
Path("build/post_ex.bin").write_bytes(ex)
colours = [c for p in pals for c in [0x0F] + [codes[i] for i in p]]
Path("build/post.inc").write_text("post_pal: .byte " + ",".join(map(str, colours)) + "\n"
    + "post_lo: .byte " + ",".join(f"<(post_ex+{n * size})" for n in range(count)) + "\n"
    + "post_hi: .byte " + ",".join(f">(post_ex+{n * size})" for n in range(count)) + "\n"
    + "post_tile: .byte " + ",".join(str(n * size & 255) for n in range(count)) + "\n")
def grey(code):
    r, g, b = NES[code]
    light = .3 * r + .6 * g + .1 * b
    return 0x00 if light < 100 else 0x10 if light < 190 else 0x30

# what the cards' colours turn into when the count runs out
Path("build/post_grey.inc").write_text("post_grey: .byte "
    + ",".join(str(0x0F if c == 0x0F else grey(c)) for c in colours) + "\n")
preview = Image.new("RGB", (count * 120, 192), (64, 64, 64))
for n in range(count):
    card = out[n * size:(n + 1) * size].reshape(ROWS, COLS, 8, 8, 3).swapaxes(1, 2).reshape(ROWS * 8, COLS * 8, 3)
    preview.paste(Image.fromarray(card), (n * 120, 0))
preview.resize((preview.width * 2, 384), Image.NEAREST).save("art/post_fight_preview.png")
print(count, "result cards")
