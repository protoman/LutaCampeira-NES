#!/usr/bin/env python3
"""art/upperland_logo.png -> the company logo shown at power on (MMC5 extended attributes)."""
import itertools
from pathlib import Path
import numpy as np
from PIL import Image

BANK = 51                  # the 4 KB tile bank after the title's three
WIDTH, TOP = 240, 96
# NES codes the logo may use, with the colours FCEUX shows
RGB = {0x02:(0,0,170), 0x12:(32,56,239), 0x07:(125,8,0), 0x16:(219,40,0), 0x17:(203,77,12),
       0x27:(255,154,56), 0x37:(255,219,170), 0x38:(255,231,163), 0x30:(255,255,255)}
CODES = [0x0F] + list(RGB)
COLS = np.array([(0, 0, 0)] + [RGB[c] for c in RGB], float)
WEIGHT = np.array([2, 4, 3], float)

logo = Image.open("art/upperland_logo.png").convert("RGBA")
back = Image.new("RGBA", logo.size, (0, 0, 0, 255))
back.alpha_composite(logo)
height = round(logo.height * WIDTH / logo.width)
screen = Image.new("RGB", (256, 240))
screen.paste(back.convert("RGB").resize((WIDTH, height), Image.LANCZOS), ((256 - WIDTH) // 2, TOP))
tiles = np.array(screen, float).reshape(30, 8, 32, 8, 3).swapaxes(1, 2).reshape(960, 64, 3)
err = np.stack([(((tiles - c) ** 2) * WEIGHT).sum(-1) for c in COLS]).astype(np.float32)

triples = list(itertools.combinations(range(1, len(CODES)), 3))
def cost(p, members=slice(None)):
    return np.minimum(err[list(p)][:, members].min(axis=0), err[0, members]).sum(axis=1)
pals = [tuple(CODES.index(c) for c in p) for p in
        ((0x02, 0x16, 0x27), (0x02, 0x27, 0x37), (0x02, 0x37, 0x30), (0x02, 0x12, 0x30))]
for _ in range(8):
    owner = np.stack([cost(p) for p in pals]).argmin(axis=0)
    new = [min(triples, key=lambda p: cost(p, owner == k).sum()) if (owner == k).any() else pals[k]
           for k in range(4)]
    if new == pals:
        break
    pals = new
owner = np.stack([cost(p) for p in pals]).argmin(axis=0)

chars, nt, out = {bytes(16): 0}, [], np.zeros((960, 64, 3), np.uint8)
for t in range(960):
    pal = (0,) + pals[owner[t]]
    idx = err[list(pal), t].argmin(axis=0)
    out[t] = COLS[list(pal)][idx]
    bits = b"".join(bytes(sum((int(idx[r * 8 + c]) >> p & 1) << (7 - c) for c in range(8))
                          for r in range(8)) for p in (0, 1))
    nt.append(chars.setdefault(bits, len(chars)))
assert len(chars) <= 256, "logo needs more than one tile bank"

Path("build/logo_chr.bin").write_bytes(b"".join(chars).ljust(4096, b"\0"))
Path("build/logo_data.bin").write_bytes(bytes(nt).ljust(1024, b"\0")
                                        + bytes(int(o) << 6 | BANK for o in owner).ljust(1024, b"\0"))
colours = [c for p in pals for c in [0x0F] + [CODES[i] for i in p]]
Path("build/logo.inc").write_text("logo_pal: .byte " + ",".join(map(str, colours)) + "\n")
Image.fromarray(out.reshape(30, 32, 8, 8, 3).swapaxes(1, 2).reshape(240, 256, 3)).resize(
    (768, 720), Image.NEAREST).save("art/logo_preview.png")
print(len(chars), "logo tiles")
