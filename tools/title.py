#!/usr/bin/env python3
"""art/start_screen.webp -> the title screen (MMC5 extended attributes, 12 KB of tiles).
The logo is scaled down from the art; the small text is redrawn at NES size."""
import itertools
import numpy as np
from pathlib import Path
from PIL import Image

FIRST_BANK = 57                  # 4 KB tile banks 57..59

FONT = {k: v.split() for k, v in {
 "A": "01110 10001 10001 11111 10001 10001 10001", "D": "11110 10001 10001 10001 10001 10001 11110",
 "E": "11111 10000 10000 11110 10000 10000 11111", "G": "01110 10001 10000 10111 10001 10001 01110",
 "I": "11111 00100 00100 00100 00100 00100 11111", "L": "10000 10000 10000 10000 10000 10000 11111",
 "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10101 10011 10001 10001",
 "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
 "R": "11110 10001 10001 11110 10100 10010 10001", "S": "01111 10000 10000 01110 00001 00001 11110",
 "T": "11111 00100 00100 00100 00100 00100 00100", "U": "10001 10001 10001 10001 10001 10001 01110",
 "C": "01110 10001 10000 10000 10000 10001 01110", "(": "00010 00100 01000 01000 01000 00100 00010",
 ")": "01000 00100 00010 00010 00010 00100 01000", "0": "01110 10001 10011 10101 11001 10001 01110",
 "2": "01110 10001 00001 00010 00100 01000 11111", "6": "00110 01000 10000 11110 10001 10001 01110"}.items()}

BOLD = {k: v.split() for k, v in {
 "A": "0011100 0110110 1100011 1100011 1111111 1100011 1100011",
 "C": "0011110 0110011 1100000 1100000 1100000 0110011 0011110",
 "D": "1111100 1100110 1100011 1100011 1100011 1100110 1111100",
 "E": "1111111 1100000 1100000 1111110 1100000 1100000 1111111",
 "I": "0111111 0001100 0001100 0001100 0001100 0001100 0111111",
 "L": "1100000 1100000 1100000 1100000 1100000 1100000 1111111",
 "N": "1100011 1110011 1111011 1111111 1101111 1100111 1100011",
 "O": "0111110 1100011 1100011 1100011 1100011 1100011 0111110",
 "P": "1111110 1100011 1100011 1111110 1100000 1100000 1100000",
 "R": "1111110 1100011 1100011 1100111 1111100 1101110 1100111",
 "S": "0111110 1100011 1100000 0111110 0000011 1100011 0111110",
 "T": "0111111 0001100 0001100 0001100 0001100 0001100 0001100",
 "U": "1100011 1100011 1100011 1100011 1100011 1100011 0111110",
 "(": "0001100 0011000 0110000 0110000 0110000 0011000 0001100",
 ")": "0011000 0001100 0000110 0000110 0000110 0001100 0011000",
 "0": "0011100 0100110 1100011 1100011 1100011 0110010 0011100",
 "2": "0111110 1100011 0000111 0011110 0111000 1110000 1111111",
 "6": "0011110 0110000 1100000 1111110 1100011 1100011 0111110"}.items()}

def big(img, y, s):
    x0 = (256 - len(s) * 8) // 2
    for i, ch in enumerate(s):
        for row, bits in enumerate(BOLD.get(ch, [])):
            for col, bit in enumerate(bits):
                if bit == "1":
                    img.putpixel((x0 + i * 8 + col, y + row), (252, 252, 252))

def text(img, y, s, colours, bold=False):
    """Centred, one letter per 8 pixels; colours gives one colour per letter row."""
    x0 = (256 - len(s) * 8) // 2
    for i, ch in enumerate(s):
        for row, bits in enumerate(FONT.get(ch, [])):
            for col, bit in enumerate(bits):
                if bit == "1":
                    for dx in (0, 1) if bold else (0,):
                        img.putpixel((x0 + i * 8 + col + dx + 1, y + row), colours[row])

NES = {0x07: (124, 8, 0), 0x16: (216, 40, 0), 0x17: (200, 76, 12), 0x27: (252, 152, 56),
       0x28: (240, 188, 60), 0x38: (252, 228, 160), 0x11: (0, 112, 236), 0x21: (60, 188, 252),
       0x31: (168, 228, 252), 0x30: (252, 252, 252)}
codes = list(NES)

src = Image.open("art/start_screen.webp").convert("RGB")
screen = Image.new("RGB", (256, 240))
screen.paste(src.crop((0, 108, 1152, 488)).resize((256, 84), Image.BOX), (0, 48))
a = np.array(screen)
BACK = 0x0F                                 # black: a blue backdrop would cost the logo a colour
NAVY = (0, 0, 0)
a[a.max(axis=2) < 80] = NAVY
screen = Image.fromarray(a)
W, P, B = NES[0x30], NES[0x31], NES[0x21]
text(screen, 137, "GUERREIROS DO MUNDO", [W, W, W, P, P, B, B], bold=True)
big(screen, 168, "PRESS START")
big(screen, 200, "(C) 2026 UPPERLAND STUDIOS")

def dist(px, c):
    e = px - np.array(c, float)
    return 2 * e[..., 0]**2 + 4 * e[..., 1]**2 + 3 * e[..., 2]**2

pix = np.array(screen, float).reshape(30, 8, 32, 8, 3).swapaxes(1, 2).reshape(960, 64, 3)
black = dist(pix, NAVY)                     # the shared backdrop colour
err = np.stack([dist(pix, NES[c]) for c in codes])

def index(*c):
    return tuple(codes.index(v) for v in c)

def cost(pal, members):
    return np.minimum(err[list(pal)][:, members].min(axis=0), black[members]).sum(axis=1)

# palettes 0 and 1 are fitted to the logo; 2 is the small text; 3 is PRESS START, which blinks
logo = np.arange(960) < 17 * 32
warm = [codes.index(c) for c in (0x07, 0x16, 0x17, 0x27, 0x28, 0x38, 0x30)]
triples = list(itertools.combinations(warm, 3))
pals = [index(0x16, 0x27, 0x28), index(0x07, 0x16, 0x30), index(0x30, 0x31, 0x21), index(0x30, 0x30, 0x30)]
everywhere = np.where(logo)[0]
for _ in range(8):
    owner = np.stack([cost(p, everywhere) for p in pals[:2]]).argmin(axis=0)
    for k in (0, 1):
        members = everywhere[owner == k]
        if len(members):
            pals[k] = min(triples, key=lambda t: cost(t, members).sum())
owner = np.full(960, 2)
owner[everywhere] = np.stack([cost(p, everywhere) for p in pals[:2]]).argmin(axis=0)
owner[21 * 32:22 * 32] = 3

tiles, nt, ex = {bytes(16): 0}, bytearray(), bytearray()
out = np.zeros((960, 64, 3), np.uint8)
for t in range(960):
    pal = pals[owner[t]]
    idx = np.stack([black[t]] + [err[c, t] for c in pal]).argmin(axis=0)
    out[t] = np.array([NAVY] + [NES[codes[c]] for c in pal], np.uint8)[idx]
    lo = bytes(sum((int(idx[r * 8 + c]) & 1) << (7 - c) for c in range(8)) for r in range(8))
    hi = bytes(sum((int(idx[r * 8 + c]) >> 1) << (7 - c) for c in range(8)) for r in range(8))
    n = tiles.setdefault(lo + hi, len(tiles))
    nt.append(n & 255)
    ex.append(int(owner[t]) << 6 | FIRST_BANK + (n >> 8))
assert len(tiles) <= 768, f"title screen has too many tiles: {len(tiles)}"

Path("build/title_chr.bin").write_bytes(b"".join(tiles).ljust(12288, b"\0"))
Path("build/title_nt.bin").write_bytes(nt + bytes(64))
Path("build/title_ex.bin").write_bytes(ex + bytes(64))
colours = [c for p in pals for c in [BACK] + [codes[i] for i in p]]
Path("build/title.inc").write_text("title_pal: .byte " + ",".join(map(str, colours)) + "\n")
preview = Image.fromarray(out.reshape(30, 32, 8, 8, 3).swapaxes(1, 2).reshape(240, 256, 3))
preview.resize((768, 720), Image.NEAREST).save("art/start_screen_preview.png")
print(f"{len(tiles)} title screen tiles")
