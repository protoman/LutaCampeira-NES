#!/usr/bin/env python3
"""data/endings.json -> the ending screens, shown when a fighter beats the last opponent.

Each picture file holds its screens one above the other on black. A screen is a full static
background (MMC5 extended attributes): the picture on top, the story text below it."""
import itertools, json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage
from boldfont import BOLD

ORDER = "kwon gaucho cosplayer capoeira indigena trucker spy fighter president billionaire puton".split()
ART_W, ART_H, ART_Y = 256, 168, 8          # room for the picture; the text is below it
TEXT_Y, LINE = 184, 10
TILE_BYTES, PER_BANK = 16384, 7            # graphics per screen; screens per 16 KB of PRG

# the colours FCEUX shows for the NES codes used here
RGB = {0x0F:(0,0,0),0x00:(117,117,117),0x10:(190,190,190),0x30:(255,255,255),0x01:(36,24,142),
       0x02:(0,0,170),0x11:(0,113,239),0x12:(32,56,239),0x21:(60,190,255),0x31:(170,231,255),
       0x05:(170,0,16),0x16:(219,40,0),0x07:(125,8,0),0x17:(203,77,12),0x27:(255,154,56),
       0x37:(255,219,170),0x28:(243,190,60),0x38:(255,231,163),0x0A:(0,81,0),0x1A:(0,170,0),
       0x2A:(77,223,73),0x13:(130,0,243),0x14:(190,0,190),0x15:(231,0,89),
       0x25:(255,117,182),0x36:(255,190,178),0x18:(138,113,0)}
CODES = list(RGB)
# only used by an ending that asks for it in "extra", so that the others keep their colours
OPTIONAL = {0x18}
COLS = np.array([RGB[c] for c in CODES], float)
WEIGHT = np.array([2, 4, 3], float)

FONT = {k: v.split() for k, v in {
 "A":"01110 10001 10001 11111 10001 10001 10001","B":"11110 10001 11110 10001 10001 10001 11110",
 "C":"01110 10001 10000 10000 10000 10001 01110","D":"11110 10001 10001 10001 10001 10001 11110",
 "E":"11111 10000 10000 11110 10000 10000 11111","F":"11111 10000 10000 11110 10000 10000 10000",
 "G":"01110 10001 10000 10111 10001 10001 01110","H":"10001 10001 10001 11111 10001 10001 10001",
 "I":"11111 00100 00100 00100 00100 00100 11111","J":"00111 00010 00010 00010 00010 10010 01100",
 "K":"10001 10010 10100 11000 10100 10010 10001","L":"10000 10000 10000 10000 10000 10000 11111",
 "M":"10001 11011 10101 10101 10001 10001 10001","N":"10001 11001 10101 10101 10011 10001 10001",
 "O":"01110 10001 10001 10001 10001 10001 01110","P":"11110 10001 10001 11110 10000 10000 10000",
 "Q":"01110 10001 10001 10001 10101 10010 01101","R":"11110 10001 10001 11110 10100 10010 10001",
 "S":"01111 10000 10000 01110 00001 00001 11110","T":"11111 00100 00100 00100 00100 00100 00100",
 "U":"10001 10001 10001 10001 10001 10001 01110","V":"10001 10001 10001 10001 10001 01010 00100",
 "W":"10001 10001 10001 10101 10101 11011 10001","X":"10001 01010 00100 00100 00100 01010 10001",
 "Y":"10001 10001 01010 00100 00100 00100 00100","Z":"11111 00001 00010 00100 01000 10000 11111",
 "!":"00100 00100 00100 00100 00100 00000 00100","?":"01110 10001 00001 00010 00100 00000 00100",
 ".":"00000 00000 00000 00000 00000 00000 00100",",":"00000 00000 00000 00000 00000 00100 01000",
 ":":"00000 00100 00000 00000 00000 00100 00000","'":"00100 00100 01000 00000 00000 00000 00000",
 "/":"00001 00001 00010 00100 01000 10000 10000",
 "-":"00000 00000 00000 01110 00000 00000 00000"}.items()}

# accented letters: the plain one with a mark two rows above it
ACCENTS = {"É": ("E", [(3, -2), (2, -1)]), "Ô": ("O", [(2, -2), (1, -1), (3, -1)])}

def panels(path):
    """The pictures of a file, top to bottom, without the black around them."""
    a = np.array(Image.open(path).convert("RGB"))
    lit = a.max(axis=2) > 24                               # the surround is true black
    out = []
    # dark rows inside a picture are bridged; the black between two pictures is much taller
    filled = ndimage.binary_closing(np.pad(lit.mean(axis=1) > .4, 40), np.ones(41))[40:-40]
    for (rows,) in ndimage.find_objects(ndimage.label(filled)[0]):
        if rows.stop - rows.start > 100:
            cols = np.where(lit[rows].mean(axis=0) > .4)[0]
            out.append(a[rows, cols[0]:cols[-1] + 1])
    return out

def shrink(a, banned):
    """To the screen's size, keeping the shape: each pixel is the commonest NES colour under it."""
    H, W = a.shape[:2]
    k = min(ART_W / W, ART_H / H)
    w, h = round(W * k), round(H * k)
    far = (((a[:, :, None].astype(float) - COLS) ** 2) * WEIGHT).sum(-1)
    far[..., banned] = np.inf
    idx = far.argmin(-1)
    dim = (a.max(axis=2) < 80) & (a.max(axis=2).astype(int) - a.min(axis=2) < 28)
    idx[dim] = CODES.index(0x0F)                           # near-black greys are black, not a hue
    cell = (np.arange(H) * h // H)[:, None] * w + (np.arange(W) * w // W)[None, :]
    count = np.bincount((cell * len(CODES) + idx).ravel(), minlength=w * h * len(CODES))
    count = count.reshape(h, w, len(CODES)).astype(float)
    count[..., CODES.index(0x0F)] *= 1.3                   # thin outlines survive
    return count.argmax(-1)

def write(img, top, lines):
    """Centred lines of text, the first one at height top."""
    for n, s in enumerate(lines):
        assert len(s) <= 42, f"text line too long ({len(s)} of 42): {s}"
        x = (256 - 6 * len(s)) // 2
        for ch in s:
            base, marks = ACCENTS.get(ch, (ch, []))
            assert ch == " " or base in FONT, f"no letter for {ch!r}"
            for col, row in marks:
                img[top + n * LINE + row, x + col] = CODES.index(0x30)
            for row, bits in enumerate(FONT.get(base, [])):
                for col, bit in enumerate(bits):
                    if bit == "1":
                        img[top + n * LINE + row, x + col] = CODES.index(0x30)
            x += 6

def write_bold(img, top, s):
    """One centred line in the start screen's lettering."""
    x = (256 - 8 * len(s)) // 2
    for i, ch in enumerate(s):
        assert ch == " " or ch in BOLD, f"no bold letter for {ch!r}"
        for row, bits in enumerate(BOLD.get(ch, [])):
            for col, bit in enumerate(bits):
                if bit == "1":
                    img[top + row, x + i * 8 + col] = CODES.index(0x30)

def screen(art, lines):
    img = np.full((240, 256), CODES.index(0x0F))
    if art is not None:
        h, w = art.shape
        x, y = (256 - w) // 2, ART_Y + (ART_H - h) // 2
        img[y:y + h, x:x + w] = art
    write(img, TEXT_Y, lines)
    return img

def convert(img, banned=(), favour=()):
    """-> 4 palettes, 960 tiles as name and extended-attribute bytes, the tile graphics, a preview."""
    tiles = COLS[img].reshape(30, 8, 32, 8, 3).swapaxes(1, 2).reshape(960, 64, 3)
    err = np.stack([(((tiles - c) ** 2) * WEIGHT).sum(-1) for c in COLS]).astype(np.float32)
    # faces are small and matter most: an error on skin counts several times over
    err *= np.where(np.isin(tiles.astype(int) @ [65536, 256, 1],
                            [np.dot(RGB[c], [65536, 256, 1]) for c in (0x27, 0x36, 0x37)]), 5.0, 1.0)
    for c in favour:                   # colours this ending must not lose
        err *= np.where((img == CODES.index(c)).reshape(30, 8, 32, 8).swapaxes(1, 2).reshape(960, 64), 3.0, 1.0)
    black = CODES.index(0x0F)
    others = [i for i in range(len(CODES)) if i != black and i not in banned]
    triples = np.array(list(itertools.combinations(others, 3)))
    def cost(p):
        return np.minimum(err[list(p)].min(axis=0), err[black]).sum(axis=1)
    def best(members, allowed):
        e = err[:, members].reshape(len(CODES), -1).T
        u, n = np.unique(e, axis=0, return_counts=True)
        u, n = u.T, n.astype(np.float32)
        scores = [np.minimum(np.minimum(u[a], u[b]), np.minimum(u[c], u[black])) @ n for a, b, c in allowed]
        return tuple(allowed[int(np.argmin(scores))])
    white = triples[(triples == CODES.index(0x30)).any(axis=1)]     # one set can draw the text
    pals = [tuple(CODES.index(c) for c in p) for p in
            ((0x07, 0x27, 0x37), (0x11, 0x21, 0x02), (0x16, 0x28, 0x1A), (0x00, 0x10, 0x30))]
    for _ in range(8):
        owner = np.stack([cost(p) for p in pals]).argmin(axis=0)
        new = [best(np.where(owner == k)[0], white if k == 3 else triples) if (owner == k).any() else pals[k]
               for k in range(4)]
        if new == pals:
            break
        pals = new
    owner = np.stack([cost(p) for p in pals]).argmin(axis=0)
    chars, nt, bank = {}, [], []
    out = np.zeros((960, 64, 3), np.uint8)
    for t in range(960):
        pal = (black,) + pals[owner[t]]
        idx = err[list(pal), t].argmin(axis=0)
        out[t] = COLS[list(pal)][idx]
        bits = b"".join(bytes(sum((int(idx[r * 8 + c]) >> p & 1) << (7 - c) for c in range(8))
                              for r in range(8)) for p in (0, 1))
        n = chars.setdefault(bits, len(chars))
        nt.append(n)
    assert len(chars) * 16 <= TILE_BYTES
    preview = Image.fromarray(out.reshape(30, 32, 8, 8, 3).swapaxes(1, 2).reshape(240, 256, 3))
    colours = [c for p in pals for c in [0x0F] + [CODES[i] for i in p]]
    return colours, nt, [int(o) for o in owner], b"".join(chars), preview

first, count, data, chr_data, windows, previews = [255] * len(ORDER), [0] * len(ORDER), [], bytearray(), [], []
def store(colours, nt, owner, chars, preview):
    # the tiles follow the result cards: 128 KB on in CHR2, four 4 KB banks to a screen
    global chr_data
    at = 32 + len(data) * 4
    windows.append(2 + at // 64)
    ex = [owner[t] << 6 | at % 64 + (nt[t] >> 8) for t in range(960)]
    data.append(bytes(n & 255 for n in nt).ljust(1024, b"\0") + bytes(ex).ljust(1024, b"\0") + bytes(colours))
    chr_data += chars.ljust(TILE_BYTES, b"\0")
    previews.append(preview)

for name, e in json.loads(Path("data/endings.json").read_text()).items():
    # without an "art" line the screens are text only, until a picture is added
    pictures = panels(e["art"]) if "art" in e else [None] * len(e["text"])
    assert len(pictures) == len(e["text"]), f"{name}: {len(pictures)} pictures, {len(e['text'])} texts"
    first[ORDER.index(name)], count[ORDER.index(name)] = len(data), len(pictures)
    banned = [CODES.index(c) for c in OPTIONAL - set(e.get("extra", []))]
    for picture, lines in zip(pictures, e["text"]):
        colours, nt, owner, chars, preview = convert(screen(None if picture is None else shrink(picture, banned), lines), banned, e.get("favour", []))
        store(colours, nt, owner, chars, preview)

# the warning shown at power on, stored as one more screen
warning = np.full((240, 256), CODES.index(0x0F))
for top, line in ((88, "THIS GAME IS A PARODY."), (104, "IT CONTAINS ADULT THEMES."),
                  (120, "NOT FOR MINORS/UNDERAGE."), (160, "PRESS START")):
    write_bold(warning, top, line)
warn_at = len(data)
store(*convert(warning, [CODES.index(c) for c in OPTIONAL]))

assert len(data) <= 4 * PER_BANK, "too many ending screens"
for b in range(4):
    Path(f"build/end_prg{b}.bin").write_bytes(b"".join(data[b * PER_BANK:(b + 1) * PER_BANK]))
Path("build/end_chr.bin").write_bytes(bytes(chr_data))
rows = lambda label, values: f"{label}: .byte " + ",".join(map(str, values)) + "\n"
Path("build/end.inc").write_text(
    f"WARN_SCREEN = {warn_at}\n" + rows("end_first", first) + rows("end_count", count) + rows("end_window", windows)
    + rows("end_bank", [0x90 + 2 * (i // PER_BANK) for i in range(len(data))])
    + rows("end_hi", [0x80 + (i % PER_BANK * 2064 >> 8) for i in range(len(data))])
    + rows("end_lo", [i % PER_BANK * 2064 & 255 for i in range(len(data))]))
sheet = Image.new("RGB", (2 * 520, -(-len(previews) // 2) * 488), (255, 0, 255))
for i, p in enumerate(previews):
    sheet.paste(p.resize((512, 480), Image.NEAREST), (i % 2 * 520, i // 2 * 488))
sheet.save("art/endings_preview.png")
print(warn_at, "ending screens and the warning")
