#!/usr/bin/env python3
"""Concept art -> 400 px stages for MMC5 extended attributes, one per fighter.
Writes build/stage_<name>_{chr,nt,ex}.bin, build/stages.inc and art/<name>_stage_preview.png."""
import collections, itertools, json
from pathlib import Path
import numpy as np
from scipy.ndimage import grey_closing, label, uniform_filter
from PIL import Image, ImageDraw, ImageEnhance
import bonus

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

BOSS_STAGES = ("president", "billionaire", "puton")

def boss(name):
    """2:1 art: scaled to the stage's width and shown whole below the health bars."""
    art = Image.open(f"art/backgrounds/clean/{name}.png").convert("RGB")
    small = ImageEnhance.Color(art).enhance(1.6).resize((400, 200), Image.BOX)
    screen = Image.new("RGB", (400, 240), small.getpixel((200, 1)))
    screen.paste(small, (0, 32))
    screen.paste(small.crop((0, 192, 400, 200)), (0, 232))
    return screen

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
    left = 0 if name == "capoeira" else (small.width - 400) // 2    # capoeira: keep the jackfruit
    return screen.crop((left, 0, left + 400, 240))

# more of the NES colours, for the palettes picked automatically
EXTRA = {0x01:(36,24,140),0x21:(60,188,252),0x05:(168,0,16),0x26:(252,116,96),0x36:(252,188,176),
         0x18:(136,112,0),0x38:(252,228,160),0x0A:(0,80,0),0x08:(80,48,0),0x1C:(0,128,136),
         0x0C:(0,64,88),0x2C:(0,232,216),0x31:(168,228,252),0x25:(252,116,180),0x35:(252,196,216),0x3A:(184,252,184)}
NES.update(EXTRA)

# NES above is the table the art is matched against when converting. SEEN is what FCEUX
# really puts on the screen (read from the emulator), used for everything you look at or paint.
FCEUX = ((117,117,117),(36,24,142),(0,0,170),(69,0,158),(142,0,117),(170,0,16),(166,0,0),(125,8,0),
       (65,44,0),(0,69,0),(0,81,0),(0,60,20),(24,60,93),(0,0,0),(0,0,0),(0,0,0),
       (190,190,190),(0,113,239),(32,56,239),(130,0,243),(190,0,190),(231,0,89),(219,40,0),(203,77,12),
       (138,113,0),(0,150,0),(0,170,0),(0,146,56),(0,130,138),(0,0,0),(0,0,0),(0,0,0),
       (255,255,255),(60,190,255),(93,150,255),(207,138,255),(247,121,255),(255,117,182),(255,117,97),(255,154,56),
       (243,190,60),(130,211,16),(77,223,73),(89,251,154),(0,235,219),(121,121,121),(0,0,0),(0,0,0),
       (255,255,255),(170,231,255),(199,215,255),(215,203,255),(255,199,255),(255,199,219),(255,190,178),(255,219,170),
       (255,231,162),(227,255,162),(170,243,190),(178,255,207),(158,255,243),(199,199,199),(0,0,0),(0,0,0))
SEEN = {code: FCEUX[code] for code in NES}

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
BY_HAND = {"fighter": [[0x0F,0x12,0x21,0x30],[0x0F,0x08,0x1A,0x2A],[0x0F,0x08,0x16,0x28],[0x0F,0x00,0x10,0x37]],
           # spy: palette 1 is for the people, so that their clothes stay apart from their skin
           "spy": [[0x0F,0x00,0x10,0x30],[0x0F,0x00,0x27,0x21],[0x0F,0x07,0x16,0x28],[0x0F,0x0C,0x00,0x21]]}

def road(tx, ty, idx):
    """The city's road, drawn by rule instead of converted: tan only in the lane lines, a
    light-grey and grey checker above, plain grey in the middle and a black and grey checker
    below. Colour set 4 is used:
    0 black, 1 grey, 2 light grey, 3 tan."""
    idx = list(idx)
    for i in range(64):
        x, y = tx * 8 + i % 8, ty * 8 + i // 8
        if y < 196:                               # the kerb stays as converted
            continue
        if 211 <= y <= 215 and (89 <= x <= 155 or 245 <= x <= 311):
            idx[i] = 3 if 212 <= y <= 214 and x not in (89, 155, 245, 311) else 0
        else:
            # of the 36 lines on screen (196-231): 30% checker, 40% plain grey, 30% checker
            other = 2 if y < 207 else 0 if y >= 221 else 1
            idx[i] = other if (x + y) & 1 else 1
            if y >= 232:                          # never shown: NTSC screens stop at line 231
                idx[i] = 0
    return idx

def clean_sky(art):
    """Redraw the city's sky by rule: dark blue above, light blue below and an even checker of
    the two between. Colour set 1 is used: 1 dark blue, 2 light blue. Clouds are fenced off by
    their black outlines, so only blue that is one with the open sky is touched."""
    blue = np.zeros((240, WIDTH), bool)
    for (tx, ty), (k, idx) in art.items():
        if k == 0:
            blue[ty*8:ty*8+8, tx*8:tx*8+8] = np.isin(np.array(idx).reshape(8, 8), (1, 2))
    black = np.zeros((240, WIDTH), bool)    # specks of black in the band go too
    for (tx, ty), (k, idx) in art.items():
        if k == 0:
            black[ty*8:ty*8+8, tx*8:tx*8+8] = np.array(idx).reshape(8, 8) == 0
    dots, _ = label(black, np.ones((3, 3)))
    specks = black & (np.bincount(dots.ravel())[dots] <= 12)
    specks[:72] = specks[104:] = False
    blue |= specks
    parts, _ = label(blue)
    sizes = np.bincount(parts.ravel())
    sky = blue & (np.isin(parts, parts[32]) | (sizes[parts] > 400))
    for (tx, ty), (k, idx) in art.items():
        if k == 0:
            idx = list(idx)
            for i in range(64):
                x, y = tx * 8 + i % 8, ty * 8 + i // 8
                if sky[y, x]:
                    idx[i] = 1 if y < 80 else 2 if y >= 96 or (x + y) & 1 else 1
            art[tx, ty] = (k, tuple(idx))

def mend_clouds(art, full):
    """Two clouds have squares that were given a set with no blue, and came out tan and grey.
    Redraw those in colour set 1: light blue inside the cloud, the sky around it, and the same
    black edge as the rest of the cloud."""
    r = np.array(full)[..., 0].astype(int)
    cloud = r >= 70                              # the sky itself has next to no red
    for (tx, ty), (k, idx) in art.items():
        if k == 0 or not (5 <= ty <= 9 and (16 <= tx <= 22 or 43 <= tx <= 49)):
            continue
        new = []
        for i in range(64):
            x, y = tx * 8 + i % 8, ty * 8 + i // 8
            if cloud[y, x]:
                new.append(2)
            elif cloud[y - 2:y, x].any() or cloud[y + 1, x]:
                new.append(0)
            else:
                new.append(1 if y < 80 or y < 96 and not (x + y) & 1 else 2)
        art[tx, ty] = (0, tuple(new))

def office(full):
    """The spy's office has no red above its floor: the metal beams are grey and dark blue-grey,
    and what was teal is light blue."""
    a = np.array(full).astype(int)
    r, g, b = a[..., 0].copy(), a[..., 1].copy(), a[..., 2].copy()
    y = np.arange(240)[:, None]
    red = (y < 130) & (r > 70) & (r > g * 1.6) & (r > b * 1.4)
    a[red & (r >= 150)] = (117, 117, 117)
    a[red & (r < 150)] = (0, 64, 88)
    a[(y < 186) & (g > r * 1.5) & (b > r * 1.5) & (g > 90) & (b > g * .85) & (b < g * 1.5)] = (60, 188, 252)
    green = (y < 186) & (g > r * 1.15) & (g > b * 1.18) & (g > 60)    # plants, map, radar
    a[green & (g >= 105)] = NES[0x1A]
    a[green & (g < 105)] = (0, 0, 0)          # the dark half, so that leaves and rings show
    return Image.fromarray(a.astype(np.uint8))

def floor(tx, ty, colours):
    """The spy's floor, drawn by rule instead of converted: its tile lines came out crooked.
    From the top: a grey and white checker, plain grey, a black and grey checker, with black
    tile lines over them: three across, and others fanning out from (200, 126). Colour set 1
    is used: 0 black, 1 grey, 2 light grey, 3 white."""
    idx = []
    for i, colour in enumerate(colours):
        x, y = tx * 8 + i % 8, ty * 8 + i // 8
        if y < 187:                               # the foot of the wall stays as converted
            idx.append({0x0F: 0, 0x10: 2, 0x30: 3}.get(colour, 1))
        elif (y >= 232                            # never shown: NTSC screens stop at line 231
              or y in (193, 203, 216)
              or any(0 <= x - (200 + k * (y - 126) // 2) < max(1, abs(k) // 2 + abs(k) % 2)
                     for k in range(-7, 8))):    # as wide as the line moves in one row: no gaps
            idx.append(0)
        else:                                     # of 45 lines: 30%, 40%, 30%
            other = 3 if y < 201 else 0 if y >= 218 else 1
            idx.append(other if (x + y) & 1 else 1)
    return idx

def drawn(name):
    full = boss(name) if name in BOSS_STAGES else avenue(name)
    if name == "spy":
        full = office(full)
    return full, BY_HAND.get(name) or choose_palettes(full)

STAGES = (("korea", korea), ("gaucho", gaucho)) + tuple(      # in the order of the fighters
    (n, lambda n=n: drawn(n)) for n in ("cosplayer", "capoeira", "indigena", "trucker", "spy", "fighter") + BOSS_STAGES)
WIDTH = 400
# Colour set 3 belongs to the bars. On these stages the game rewrites it in the black strip under
# them, so the scenery below gets three colours of its own.
BELOW = {"fighter": [0x0F, 0x0C, 0x00, 0x10], "cosplayer": [0x0F, 0x00, 0x16, 0x17], "spy": [0x0F, 0x0C, 0x21, 0x1A]}
CITY_TRUNKS = (5, 12, 18, 19, 34, 35, 41, 42, 48, 49)    # squares below the tree crowns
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

def error(full, pals):
    """How far the best palettes per tile stay from the picture."""
    a = np.array(full, float)[32:].reshape(26, 8, 50, 8, 3).swapaxes(1, 2).reshape(-1, 64, 3)
    w = np.array([2, 4, 3], float)
    tile = []
    for n, p in enumerate(pals):
        cols = np.array([SEEN[c] for c in p if not (n == 2 and c == 0x28)], float)
        tile.append((((a[:, :, None] - cols) ** 2) * w).sum(-1).min(-1).sum(-1))
    return np.min(tile, axis=0).sum()

def exact_palettes(full):
    """For a painted stage: try every combination and keep the one that shows the most
    squares exactly. Returns None for pictures with too many colours to search."""
    nes = np.array(list(SEEN.values()), float)
    a = np.array(full, float)[32:]
    code = np.array(list(SEEN))[(((a[:, :, None] - nes) ** 2) * [2, 4, 3]).sum(-1).argmin(-1)]
    tiles = collections.Counter()
    for y in range(0, 208, 8):
        for x in range(0, 400, 8):
            tiles[frozenset(int(c) for c in code[y:y+8, x:x+8].flat) - {0x0F}] += 1
    colours = sorted(set().union(*tiles))
    if len(colours) > 14:
        return None
    colours += [c for c in (0x07, 0x00, 0x30) if c not in colours][:max(0, 3 - len(colours))]
    sets = [s for s in tiles if s]
    weight = np.array([tiles[s] for s in sets])
    triples = list(itertools.combinations(colours, 3))
    covers = np.array([[s <= set(t) for s in sets] for t in triples])
    # the HUD's set holds red and yellow: scenery may use one free colour and the red
    hud = [(c, np.array([s <= {c, 0x16} for s in sets]))
           for c in (0x07, 0x06, 0x17, 0x00, 0x10, 0x30, 0x27, 0x37)]
    best = None
    for c, h in hud:
        left = weight * ~h
        for i in range(len(triples)):
            two = covers[i] | covers                     # with every second triple
            gain = two @ left
            for j in np.argsort(gain)[::-1][:12]:        # the best pairs get a third
                third = (two[j] | covers) @ left
                k = int(third.argmax())
                if best is None or third[k] + (weight * h).sum() > best[0]:
                    best = third[k] + (weight * h).sum(), c, triples[i], triples[int(j)], triples[k]
    _, c, one, two, three = best
    return [[0x0F, *one], [0x0F, *two], [0x0F, c, 0x16, 0x28], [0x0F, *three]]

def wrong_squares(full, pals):
    a = np.array(full, float)[32:].reshape(26, 8, 50, 8, 3).swapaxes(1, 2).reshape(-1, 64, 3)
    nes = np.array(list(SEEN.values()), float)
    a = nes[(((a[:, :, None] - nes) ** 2) * [2, 4, 3]).sum(-1).argmin(-1)]
    fits = [np.abs(a[:, :, None] - np.array([SEEN[c] for c in p if not (n == 2 and c == 0x28)], float))
            .sum(-1).min(-1).max(-1) == 0 for n, p in enumerate(pals)]
    return int((~np.any(fits, axis=0)).sum())

# colour sets fixed by hand for a painted stage, so that what goes with what is known
PAINT_SETS = {"cosplayer": [[0x0F,0x00,0x10,0x37], [0x0F,0x21,0x1A,0x0A], [0x0F,0x17,0x16,0x28], [0x0F,0x21,0x30,0x37]],
              "indigena": [[0x0F,0x21,0x31,0x30], [0x0F,0x21,0x1A,0x0A], [0x0F,0x07,0x16,0x28], [0x0F,0x07,0x17,0x27]],
              "trucker": [[0x0F,0x21,0x31,0x30], [0x0F,0x00,0x10,0x30], [0x0F,0x17,0x16,0x28], [0x0F,0x07,0x00,0x27]],
              "capoeira": [[0x0F,0x21,0x31,0x37], [0x0F,0x21,0x2A,0x0A], [0x0F,0x08,0x16,0x28], [0x0F,0x17,0x27,0x37]],
              "fighter": BY_HAND["fighter"], "spy": BY_HAND["spy"]}

def repainted(path, pals):
    """A hand-repainted stage (400x240, or a whole multiple): keep the old palettes unless
    others reproduce it better."""
    im = Image.open(path).convert("RGB")
    assert im.width % 400 == 0 and im.height == im.width // 400 * 240, f"{path}: must be 400x240 or a multiple"
    im = im.resize((400, 240), Image.NEAREST)
    # files painted in the old export colours still mean the same NES colours
    old = {NES[c]: SEEN[c] for c in NES if NES[c] not in SEEN.values()}
    im.putdata([old.get(p, p) for p in im.getdata()])
    if error(im, pals):
        pals = min((p for p in (pals, choose_palettes(im), exact_palettes(im)) if p),
                   key=lambda p: wrong_squares(im, p))
    return im, pals

DETAIL = 8          # brightness step in the art that must still be visible afterwards
LINE = 28           # how much darker than its sides a thin line is
WEIGHT = np.array([2, 4, 3], float)
LUMA = np.array([.3, .59, .11])

def fit(px, step, line, palette, usable, keep):
    """Nearest colours, then a second tone wherever that left a detailed area flat.
    px: the square's 64 colours; step: how much brighter each is than its surroundings.
    Returns (score, colour numbers)."""
    cols = np.array([NES[palette[i]] for i in usable], float)
    far = (((px[:, None] - cols) ** 2) * WEIGHT).sum(-1)       # pixel x colour
    pick = far.argmin(1)
    light = cols @ LUMA
    between = (((cols[:, None] - cols) ** 2) * WEIGHT).sum(-1)
    for c in np.unique(pick):
        group = pick == c
        group &= far[np.arange(64), pick] > keep    # already right: leave it
        if group.sum() < 6:
            continue
        for wanted, others in ((group & (step < -DETAIL), light < light[c] - 24),
                               (group & (step > 2.5 * DETAIL), (light > light[c] + 24) & (between[c] < 120000))):
            if wanted.any() and others.any():
                choice = np.flatnonzero(others)
                pick[wanted] = choice[far[np.ix_(wanted, choice)].argmin(1)]
    pick[line] = 0                              # the art's own lines are drawn in black
    grid = pick.reshape(8, 8)
    edge = np.zeros((8, 8), bool)
    edge[1:] |= grid[1:] != grid[:-1]; edge[:-1] |= grid[1:] != grid[:-1]
    edge[:, 1:] |= grid[:, 1:] != grid[:, :-1]; edge[:, :-1] |= grid[:, 1:] != grid[:, :-1]
    lost = ((np.abs(step) > DETAIL) & ~edge.ravel()).sum()
    score = far[np.arange(64), pick].sum() + 3000 * lost
    return score, [usable[i] for i in pick]

# converted and approved before the converter knew the emulator's colours: left as they look
OLD_LOOK = ("korea", "gaucho", "cosplayer", "capoeira", "indigena", "trucker", "spy", "fighter")
TABLE = dict(NES)

data, pals, bars = [], [], []
splits, above, below = [], [], []
shared = {}                     # what the stage editor needs to know about each stage
edited = set()
for number, (name, draw) in enumerate(STAGES):
    NES.update(TABLE if name in OLD_LOOK else SEEN)    # new art is converted by screen colours
    full, PALS = draw()
    mine = Path(f"art/redraw/{name}.png")
    custom = Path(f"art/redraw/{name}.json")      # colour sets saved by the stage editor
    custom = json.loads(custom.read_text()) if custom.exists() else None
    if custom:
        for c in (c for colours in custom["sets"] for c in colours):
            if c not in NES:
                NES[c] = SEEN[c] = FCEUX[c]
    if mine.exists():
        full, PALS = repainted(mine, PALS)
    PALS = PAINT_SETS.get(name, PALS)    # the same before and after you paint
    assert full.width == WIDTH
    HUD = PALS[2]
    if custom:
        mineset = [[0x0F] + colours for colours in custom["sets"]]
        PALS = mineset[:2] + [HUD] + mineset[3:]
        BELOW.pop(name, None)
        if custom["split"]:
            BELOW[name] = mineset[2]
    if name in BELOW:
        PALS = PALS[:2] + [BELOW[name]] + PALS[3:]
    BAR_FULL = HUD.index(0x28)           # which colour of palette 2 is the health bar's yellow
    assert HUD[2] == 0x16                # lost health is drawn with colour 2: red
    base = number * 4                    # first 4 KB tile bank of this stage
    art = {}                             # (column, row) -> (palette, colour numbers)
    lum = np.array(full.convert("L"), float)
    around = uniform_filter(lum, 5)
    lines = (grey_closing(lum, 3) - lum > LINE) & (lum < 150)     # thin and darker than both sides
    keep_detail = name not in ("korea", "gaucho") and not mine.exists()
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
            if name == "fighter" and sum(b > 150 and b > r * 1.5 for r, g, b in px) >= 4:
                allowed = [k for k in allowed if k != 2]    # no grey boxes in the sky
            if mine.exists():              # you painted it: no corrections of mine
                allowed = range(len(PALS))
            for k in allowed:
                p = PALS[k]
                # the bar's yellow is kept off the scenery, which it would recolour
                usable = [i for i in range(4) if not (k == 2 and i == BAR_FULL and name not in BELOW)]
                if keep_detail and sum(g > r * 1.1 and g > b * 1.2 for r, g, b in px) < 6:
                    usable = [i for i in usable if not (              # no green where the art has none
                        NES[p[i]][1] > NES[p[i]][0] * 1.3 and NES[p[i]][1] > NES[p[i]][2] * 1.3)]
                if name == "fighter" and not mine.exists():    # no red in the city, brown only on trees
                    tree = ty < 19 and (sum(g > r * 1.1 and g > b * 1.2 for r, g, b in px) >= 6
                                        or ty == 18 and tx in CITY_TRUNKS)    # people come first
                    usable = [i for i in usable if (k == 2 or p[i] != 0x16) and (tree or p[i] != 0x08)]
                if keep_detail:
                    cell = np.s_[ty*8:ty*8+8, tx*8:tx*8+8]
                    err, idx = fit(np.array(px, float), (lum - around)[cell].ravel(), lines[cell].ravel(), p, usable,
                                   -1 if name == "capoeira" else 6000)
                else:
                    table = SEEN if mine.exists() else NES
                    idx = [min(usable, key=lambda i: dist(c, table[p[i]])) for c in px]
                    err = sum(dist(c, table[p[i]]) for c, i in zip(px, idx))
                if best is None or err < best[0]:
                    best = (err, k, idx)
            if name == "fighter" and not mine.exists() and ty >= 24:
                best = (best[0], best[1], road(tx, ty, best[2]))
            if name == "spy" and not mine.exists() and ty >= 23:
                best = (best[0], 0, floor(tx, ty, [PALS[best[1]][i] for i in best[2]]))
            art[tx, ty] = (best[1], tuple(best[2]))

    if name == "fighter" and not mine.exists():
        clean_sky(art)
        mend_clouds(art, full)

    count = collections.Counter(idx for _, idx in art.values())
    wanted = hud_tiles + [t for t, _ in count.most_common() if t not in hud_tiles]
    kept = wanted
    if len(wanted) > LIMIT:
        shapes = np.array(wanted, np.int8)
        apart = np.stack([(shapes != s).sum(1) for s in shapes]).astype(float)
        np.fill_diagonal(apart, np.inf)
        weight = np.array([count[t] for t in wanted], float)
        weight[:len(hud_tiles)] = np.inf
        if name == "cosplayer":    # a stray colour shows badly in the open sky: merge lower down
            sky = {idx for (tx, ty), (k, idx) in art.items() if ty < 10}
            weight[[t in sky for t in wanted]] = np.inf
        alive, twin = np.ones(len(wanted), bool), {}
        for _ in range(len(wanted) - LIMIT):
            near = apart.argmin(1)
            cost = np.where(alive, apart[np.arange(len(wanted)), near] * weight, np.inf)
            gone = int(cost.argmin())
            into = int(near[gone])
            alive[gone] = False
            apart[:, gone] = np.inf
            weight[into] += weight[gone]
            twin[wanted[gone]] = wanted[into]
        for cell, (k, idx) in art.items():
            while idx in twin:
                idx = twin[idx]
            art[cell] = (k, idx)
        kept = [t for t, a in zip(wanted, alive) if a]
    number_of = {t: i for i, t in enumerate(kept)}
    cells, preview = {}, Image.new("RGB", (WIDTH, 240))
    for (tx, ty), (k, idx) in art.items():
        n = number_of[idx]
        cells[tx, ty] = (n & 255, k << 6 | base + (n >> 8))
        t = Image.new("RGB", (8, 8)); t.putdata([SEEN[PALS[k][i]] for i in idx])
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
    pals.append(",".join(str(c) for p in PALS[:2] + [HUD] + PALS[3:] for c in p))
    splits.append(int(name in BELOW))
    shared[name] = {"sets": [q[1:] for q in PALS], "split": name in BELOW, "hud": HUD[1:], "bar": BAR_FULL}
    above.append(HUD[1:])
    below.append(PALS[2][1:])
    bars.append(str(BAR_FULL))
    # an export you have painted on is never overwritten
    last, sheet = Path(f"art/{name}_stage_preview.png"), Path(f"art/redraw/export/{name}.png")
    if sheet.exists() and last.exists() and Image.open(sheet).convert("RGB").tobytes() != Image.open(last).convert("RGB").tobytes():
        edited.add(name)
        if not mine.exists():
            print(f"{name}: {sheet} was edited. Save it as {mine} to use it.")
    preview.save(last)
    if mine.exists():                    # mark the tiles that could not be shown as painted
        nes = np.array(list(SEEN.values()), float)
        a = np.array(full, float)
        snapped = nes[(((a[:, :, None] - nes) ** 2) * [2, 4, 3]).sum(-1).argmin(-1)]
        wrong = (np.abs(snapped - np.array(preview, float)).sum(-1) > 0)
        bad = [(x, y) for y in range(32, 240, 8) for x in range(0, 400, 8) if wrong[y:y+8, x:x+8].any()]
        marked = preview.copy()
        for x, y in bad:
            ImageDraw.Draw(marked).rectangle([x, y, x + 7, y + 7], outline=(255, 0, 255))
        marked.resize((1600, 960), Image.NEAREST).save(f"art/redraw/{name}_problems.png")
        print(f"{name}: using your repaint, {len(bad)} tiles differ from it (art/redraw/{name}_problems.png)")
    print(f"{name}: {len(wanted)} stage tiles" + (f", cut to {LIMIT}" if len(wanted) > LIMIT else ""))

lines, p, bar, split, up, down = bonus.build(len(STAGES), SEEN, planes)      # the twelfth
data += lines; pals.append(p); bars.append(bar); splits.append(split); above.append(up); below.append(down)
lines, p, bar, split, up, down = bonus.build_tiles(len(STAGES) + 1, SEEN, planes)
data += lines; pals.append(p); bars.append(bar); splits.append(split); above.append(up); below.append(down)
lines, p, bar, split, up, down = bonus.build_ring(len(STAGES) + 2, SEEN, planes)
data += lines; pals.append(p); bars.append(bar); splits.append(split); above.append(up); below.append(down)

Path("build/stage_colours.json").write_text(json.dumps({"colours": FCEUX, "stages": shared,
                                                       "hud_tiles": [list(t) for t in hud_tiles]}))
n = range(len(pals))
Path("build/stages.inc").write_text(
    f"STAGE_COLS = {WIDTH // 8}\nCAM_MAX = {WIDTH - 256}\n" + "\n".join(data)
    + "\n.segment \"RODATA\"\n"
    + "stage_banks: .byte " + ",".join(str(0x88 + i // 4 * 2) for i in n) + "\n"
    + "stage_pals: .byte " + ",".join(pals) + "\n"
    + "stage_bars: .byte " + ",".join(bars) + "\n"
    + "stage_split: .byte " + ",".join(map(str, splits)) + "\n"
    + "".join(f"{label}{c}: .byte " + ",".join(str(t[c]) for t in table) + "\n"
              for label, table in (("hud_col", above), ("art_col", below)) for c in range(3))
    + "stage_nth: .byte " + ",".join(f">stage{i}_nt" for i in n) + "\n"
    + "stage_lol: .byte " + ",".join(f"<stage{i}_lo" for i in n) + "\n"
    + "stage_loh: .byte " + ",".join(f">stage{i}_lo" for i in n) + "\n"
    + "stage_hil: .byte " + ",".join(f"<stage{i}_hi" for i in n) + "\n"
    + "stage_hih: .byte " + ",".join(f">stage{i}_hi" for i in n) + "\n")

# files to paint over: each stage as the game shows it, and the colours it can use
out = Path("art/redraw/export")
out.mkdir(parents=True, exist_ok=True)
def swatches(path, rows):
    im = Image.new("RGB", (60 + 56 * max(len(r) for _, r in rows), 40 * len(rows)), (90, 90, 90))
    d = ImageDraw.Draw(im)
    for y, (label, row) in enumerate(rows):
        d.text((6, y * 40 + 14), label, fill=(255, 255, 255))
        for x, c in enumerate(row):
            d.rectangle([60 + x * 56, y * 40 + 2, 60 + x * 56 + 52, y * 40 + 26], fill=SEEN[c])
            d.text((62 + x * 56, y * 40 + 28), "#%02X%02X%02X" % SEEN[c], fill=(255, 255, 255))
    im.save(path)
for (name, _), p in zip(STAGES, pals):
    p = [int(c) for c in p.split(",")]
    if name in BELOW:
        p[8:12] = BELOW[name]
    if name not in edited:
        Image.open(f"art/{name}_stage_preview.png").save(out / f"{name}.png")
    swatches(out / f"{name}_colours.png", [(f"set {i + 1}", p[i * 4:i * 4 + 4]) for i in range(4)])
every = [c for c in NES]
swatches(out / "all_colours.png", [("", every[i:i + 8]) for i in range(0, len(every), 8)])
