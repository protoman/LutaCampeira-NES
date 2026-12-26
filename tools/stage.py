#!/usr/bin/env python3
"""Concept art -> 400 px stages for MMC5 extended attributes, one per fighter.
Writes build/stage_<name>_{chr,nt,ex}.bin, build/stages.inc and art/<name>_stage_preview.png."""
import collections, itertools
from pathlib import Path
import numpy as np
from PIL import Image, ImageEnhance

NES = {0x0F:(0,0,0),0x02:(16,24,160),0x12:(48,104,248),0x30:(248,248,248),0x07:(96,40,0),
       0x1A:(0,152,0),0x2A:(88,200,40),0x06:(128,16,0),0x16:(200,48,8),0x17:(168,88,16),
       0x11:(0,112,236),0x21:(60,188,252),0x27:(232,128,56),0x28:(232,184,40),0x37:(232,208,128),0x00:(104,104,104),0x10:(176,176,176)}

def to_screen(src, width):
    """6:1 is the mockups' pixel size: drop the HUD and repeat floor down to 240 lines."""
    small = src.crop((0, 180, src.width, 1020)).resize((width, 140), Image.NEAREST)
    screen = Image.new("RGB", (width, 240))
    screen.paste(small, (0, 32))
    for y in range(172, 240, 28):
        screen.paste(small.crop((0, 112, width, 140)), (0, y))
    return screen

def korea():
    center, half = 206, 200      # the temple's centre line; pixels kept left of it
    src = Image.open("art/concept_korean_fighter.png").convert("RGB")
    # paint out the fighter with the clean wall and floor to its right, then the KO box
    src.paste(src.crop((600, 560, 900, 915)), (250, 560))
    src.paste(src.crop((590, 180, 710, 192)), (710, 180))
    left = to_screen(src, 256).crop((center - half, 0, center, 240))
    full = Image.new("RGB", (2 * half, 240))
    full.paste(left, (0, 0))
    full.paste(left.transpose(Image.FLIP_LEFT_RIGHT), (half, 0))
    return full, [[0x0F,0x02,0x12,0x30],[0x0F,0x07,0x1A,0x12],[0x0F,0x06,0x16,0x28],[0x0F,0x00,0x10,0x30]]

def gaucho():
    """Not mirrored: the church ends the picture, open field carries on to its right."""
    art = Image.open("art/gaucho.png").convert("RGB")
    src = art.copy()
    sky = art.getpixel((640, 230))
    src.paste(sky, (700, 178, 840, 196))                      # KO box
    # paint out the fighter: field from beside the church, fence and ground from the right
    for x in range(250, 562, 108):
        src.paste(art.crop((560, 540, 560 + min(108, 562 - x), 630)), (x, 540))
    src.paste(art.crop((732, 630, 1044, 915)), (250, 630))
    wide = Image.new("RGB", (400 * 6, 1024), sky)
    wide.paste(src, (0, 0))
    for x in range(1536, wide.width, 180):
        wide.paste(src.crop((480, 462, 660, 630)), (x, 462))  # hills and grass
        wide.paste(src.crop((732, 630, 912, 1024)), (x, 630)) # fence and ground
    wide.paste(sky, (1400, 225, 1536, 290))                   # the cloud cut by the edge
    cloud = art.crop((448, 225, 690, 290))
    wide.paste(cloud, (1400, 232))
    wide.paste(art.crop((650, 330, 790, 382)), (2040, 300))
    return to_screen(wide, 400), [[0x0F,0x02,0x12,0x30],[0x0F,0x1A,0x2A,0x12],
                                  [0x0F,0x28,0x16,0x27],[0x0F,0x17,0x37,0x1A]]

def avenue(name):
    """The wide art in art/backgrounds: its middle, with the fighters' feet on the floor."""
    art = Image.open(f"art/backgrounds/{name}.webp").convert("RGB")
    if name == "spy":       # red clothes would land on the skin's orange: draw them teal
        a = np.array(art).astype(int)
        band = a[315:465]
        r, g, b = band[..., 0], band[..., 1], band[..., 2]
        band[(r > 110) & (r > g * 1.9) & (r > b * 1.5)] = (0, 128, 136)
        dress = a[345:425]                  # yellow dresses too (below the heads: blonde hair stays)
        r, g, b = dress[..., 0], dress[..., 1], dress[..., 2]
        dress[(r > 140) & (g > 105) & (b < g * .58)] = (0, 128, 136)
        art = Image.fromarray(a.astype(np.uint8))
    art = ImageEnhance.Color(art).enhance(1.6)          # or dull greens and bricks turn grey
    s = .33
    small = art.resize((round(art.width * s), round(art.height * s)), Image.BOX)
    screen = Image.new("RGB", (small.width, 240), art.getpixel((art.width // 2, 2)))
    top = 208 - round(530 * s)
    screen.paste(small, (0, top))
    screen.paste(small.crop((0, small.height - 8, small.width, small.height)), (0, top + small.height))
    left = (small.width - 400) // 2
    return screen.crop((left, 0, left + 400, 240))

# more of the NES colours, for the palettes picked automatically
EXTRA = {0x01:(36,24,140),0x21:(60,188,252),0x05:(168,0,16),0x26:(252,116,96),0x36:(252,188,176),
         0x18:(136,112,0),0x38:(252,228,160),0x0A:(0,80,0),0x08:(80,48,0),0x1C:(0,128,136),
         0x2C:(0,232,216),0x31:(168,228,252),0x25:(252,116,180),0x35:(252,196,216),0x3A:(184,252,184)}
NES.update(EXTRA)

def choose_palettes(full):
    """Four palettes of black + three colours, fitted to the art. Palette 2 also draws the
    HUD: its third colour is the health bar's yellow (kept off the scenery) after the red."""
    a = np.array(full, float)[32:].reshape(26, 8, 50, 8, 3).swapaxes(1, 2).reshape(-1, 64, 3)
    codes = [c for c in NES if c != 0x0F]
    cols = np.array([NES[c] for c in codes], float)
    w = np.array([2, 4, 3], float)
    err = np.stack([(((a - c) ** 2) * w).sum(-1) for c in cols])        # colour, tile, pixel
    black = ((a ** 2) * w).sum(-1)
    free = np.array(list(itertools.combinations(range(len(codes)), 3)))
    hud = np.array([[codes.index(c), codes.index(0x16)] for c in (0x07, 0x06, 0x17, 0x00, 0x10, 0x30, 0x27, 0x37)])

    def fit(tiles, members):
        e = err[:, tiles].reshape(len(codes), -1)
        k = black[tiles].ravel()
        step = max(1, len(k) // 3000)                   # a sample is enough
        e, k = e[:, ::step].astype(np.float32), k[::step].astype(np.float32)
        best = None
        for i in range(0, len(members), 512):
            m = members[i:i + 512]
            score = np.minimum(e[m].min(axis=1), k).sum(axis=1)
            j = int(score.argmin())
            if best is None or score[j] < best[0]:
                best = score[j], list(m[j])
        return best[1]

    def cost(p):
        return np.minimum(err[p].min(axis=0), black).sum(axis=1)

    at = lambda *c: [codes.index(v) for v in c]
    pals = [at(0x12, 0x21, 0x30), at(0x0A, 0x1A, 0x17), at(0x07, 0x16), at(0x00, 0x10, 0x37)]
    for _ in range(10):
        owner = np.stack([cost(p) for p in pals]).argmin(axis=0)
        new = [fit(np.where(owner == n)[0], hud if n == 2 else free) if (owner == n).any() else pals[n]
               for n in range(4)]
        if new == pals:
            break
        pals = new
    out = [[0x0F] + [codes[i] for i in p] for p in pals]
    out[2].append(0x28)
    return out

# the city's palettes were picked by hand: automatic ones turn its road orange
BY_HAND = {"fighter": [[0x0F,0x12,0x21,0x30],[0x0F,0x07,0x1A,0x2A],[0x0F,0x07,0x16,0x28],[0x0F,0x00,0x10,0x37]],
           # spy: palette 1 is for the people, so that their clothes stay apart from their skin
           "spy": [[0x0F,0x00,0x10,0x30],[0x0F,0x00,0x27,0x1C],[0x0F,0x07,0x16,0x28],[0x0F,0x07,0x00,0x1C]]}

def drawn(name):
    full = avenue(name)
    return full, BY_HAND.get(name) or choose_palettes(full)

STAGES = (("korea", korea), ("gaucho", gaucho)) + tuple(      # in the order of the fighters
    (n, lambda n=n: drawn(n)) for n in ("cosplayer", "capoeira", "indigena", "trucker", "spy", "fighter"))
WIDTH = 400
LIMIT = 1024                        # tiles per stage: four 4 KB banks

def dist(a, b): return 2*(a[0]-b[0])**2 + 4*(a[1]-b[1])**2 + 3*(a[2]-b[2])**2

def planes(idx):
    lo, hi = [], []
    for row in range(8):
        a = b = 0
        for col in range(8):
            v = idx[row * 8 + col]
            a |= (v & 1) << (7 - col); b |= (v >> 1) << (7 - col)
        lo.append(a); hi.append(b)
    return bytes(lo + hi)

# tiles 0..3 are solid colours, used by the HUD; 4 and 5 are the round marks
hud_tiles = [tuple([c] * 64) for c in range(4)]
for ring in (True, False):
    dot = []
    for y in range(8):
        for x in range(8):
            r = (x - 3.5) ** 2 + (y - 3.5) ** 2
            dot.append((1 if r > 5 else 0) if ring and r <= 13 else (2 if not ring and r <= 13 else 0))
    hud_tiles.append(tuple(dot))

data, pals, bars = [], [], []
for number, (name, draw) in enumerate(STAGES):
    full, PALS = draw()
    assert full.width == WIDTH
    BAR_FULL = PALS[2].index(0x28)       # which colour of palette 2 is the health bar's yellow
    assert PALS[2][2] == 0x16            # lost health is drawn with colour 2: red
    base = number * 4                    # first 4 KB tile bank of this stage
    art = {}                             # (column, row) -> (palette, colour numbers)
    for ty in range(4, 30):
        for tx in range(WIDTH // 8):
            px = list(full.crop((tx*8, ty*8, tx*8+8, ty*8+8)).getdata())
            best = None
            # the gaucho's dirt floor keeps to one palette, or it turns orange
            allowed = [3] if name == "gaucho" and ty >= 16 or name == "fighter" and ty >= 22 else range(len(PALS))
            # no green palette on tiles that have no green in the art (church against sky)
            if name == "gaucho" and ty < 16 and sum(g > r * 1.1 and g > b * 1.2 for r, g, b in px) < 8:
                allowed = [0, 2, 3]
            if name == "spy" and 17 <= ty <= 23 and sum(
                    (r > 150 and r > g * 1.15 and g > b) or (g > r * 2 and b > r * 2) for r, g, b in px) >= 3:
                allowed = [1]
            for k in allowed:
                p = PALS[k]
                # the bar's yellow is kept off the scenery, which it would recolour
                usable = [i for i in range(4) if not (k == 2 and i == BAR_FULL)]
                idx = [min(usable, key=lambda i: dist(c, NES[p[i]])) for c in px]
                err = sum(dist(c, NES[p[i]]) for c, i in zip(px, idx))
                if best is None or err < best[0]:
                    best = (err, k, idx)
            art[tx, ty] = (best[1], tuple(best[2]))

    count = collections.Counter(idx for _, idx in art.values())
    wanted = hud_tiles + [t for t, _ in count.most_common() if t not in hud_tiles]
    kept = wanted[:LIMIT]
    if len(wanted) > LIMIT:              # too busy: the rarest tiles borrow the closest one
        shapes = np.array(kept)
        chosen = set(kept)
        for cell, (k, idx) in art.items():
            if idx in chosen:
                continue
            rgb = np.array([NES[c] for c in PALS[k]], float)
            d = (((rgb[shapes] - rgb[list(idx)]) ** 2) * [2, 4, 3]).sum(axis=(1, 2))
            art[cell] = (k, kept[int(d.argmin())])
    number_of = {t: i for i, t in enumerate(kept)}
    cells, preview = {}, Image.new("RGB", (WIDTH, 240))
    for (tx, ty), (k, idx) in art.items():
        n = number_of[idx]
        cells[tx, ty] = (n & 255, k << 6 | base + (n >> 8))
        t = Image.new("RGB", (8, 8)); t.putdata([NES[PALS[k][i]] for i in idx])
        preview.paste(t, (tx*8, ty*8))

    nt = bytearray()
    for screen_no in range(2):
        for ty in range(30):
            nt += bytes(cells.get((screen_no * 32 + tx, ty), (0, 0))[0] for tx in range(32))
        nt += bytes(64)
    ex = bytes(cells[tx, ty][1] for tx in range(WIDTH // 8) for ty in range(4, 30))
    cols = WIDTH // 8
    Path(f"build/stage_{name}_chr.bin").write_bytes(b"".join(map(planes, kept)).ljust(LIMIT * 16, b"\0"))
    Path(f"build/stage_{name}_nt.bin").write_bytes(nt)
    Path(f"build/stage_{name}_ex.bin").write_bytes(ex)
    data += [f".segment \"STAGES{number // 4}\"", ".align 256",     # maps are copied by whole pages
             f"stage{number}_nt: .incbin \"build/stage_{name}_nt.bin\"",
             f"stage{number}_ex: .incbin \"build/stage_{name}_ex.bin\"",
             f"stage{number}_lo: .byte " + ",".join(f"<(stage{number}_ex+{c*26})" for c in range(cols)),
             f"stage{number}_hi: .byte " + ",".join(f">(stage{number}_ex+{c*26})" for c in range(cols))]
    pals.append(",".join(str(c) for p in PALS for c in p))
    bars.append(str(BAR_FULL))
    preview.save(f"art/{name}_stage_preview.png")
    print(f"{name}: {len(wanted)} stage tiles" + (f", cut to {LIMIT}" if len(wanted) > LIMIT else ""))

n = range(len(STAGES))
Path("build/stages.inc").write_text(
    f"STAGE_COLS = {WIDTH // 8}\nCAM_MAX = {WIDTH - 256}\n" + "\n".join(data)
    + "\n.segment \"RODATA\"\n"
    + "stage_banks: .byte " + ",".join(str(0x88 + i // 4 * 2) for i in n) + "\n"
    + "stage_pals: .byte " + ",".join(pals) + "\n"
    + "stage_bars: .byte " + ",".join(bars) + "\n"
    + "stage_nth: .byte " + ",".join(f">stage{i}_nt" for i in n) + "\n"
    + "stage_lol: .byte " + ",".join(f"<stage{i}_lo" for i in n) + "\n"
    + "stage_loh: .byte " + ",".join(f">stage{i}_lo" for i in n) + "\n"
    + "stage_hil: .byte " + ",".join(f"<stage{i}_hi" for i in n) + "\n"
    + "stage_hih: .byte " + ",".join(f">stage{i}_hi" for i in n) + "\n")
