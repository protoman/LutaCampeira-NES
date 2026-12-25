#!/usr/bin/env python3
"""Concept art (argument: korea or gaucho) -> a 400 px stage for MMC5 extended attributes.
Writes build/stage_{chr,nt,ex,cols}.bin/.inc and build/stage_preview.png."""
import sys
from pathlib import Path
from PIL import Image

NES = {0x0F:(0,0,0),0x02:(16,24,160),0x12:(48,104,248),0x30:(248,248,248),0x07:(96,40,0),
       0x1A:(0,152,0),0x2A:(88,200,40),0x06:(128,16,0),0x16:(200,48,8),0x17:(168,88,16),
       0x27:(232,128,56),0x37:(232,208,128),0x00:(104,104,104),0x10:(176,176,176)}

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
    return full, [[0x0F,0x02,0x12,0x30],[0x0F,0x07,0x1A,0x12],[0x0F,0x06,0x16,0x1A],[0x0F,0x00,0x10,0x30]]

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
                                  [0x0F,0x07,0x16,0x27],[0x0F,0x17,0x37,0x1A]]

name = sys.argv[1] if len(sys.argv) > 1 else "korea"
full, PALS = {"korea": korea, "gaucho": gaucho}[name]()
WIDTH = full.width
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

# tiles 0..3 are solid colours, used by the HUD
tiles = {planes([c] * 64): c for c in range(4)}
for n, ring in ((4, True), (5, False)):
    dot = []
    for y in range(8):
        for x in range(8):
            r = (x - 3.5) ** 2 + (y - 3.5) ** 2
            dot.append((1 if r > 5 else 0) if ring and r <= 13 else (2 if not ring and r <= 13 else 0))
    tiles[planes(dot)] = n
cells = {}                       # (column, row) -> (tile number, attribute byte)
preview = Image.new("RGB", (WIDTH, 240))
for ty in range(4, 30):
    for tx in range(WIDTH // 8):
        px = list(full.crop((tx*8, ty*8, tx*8+8, ty*8+8)).getdata())
        best = None
        # the gaucho's dirt floor keeps to one palette, or it turns orange
        allowed = [3] if name == "gaucho" and ty >= 16 else range(len(PALS))
        # no green palette on tiles that have no green in the art (church against sky)
        if name == "gaucho" and ty < 16 and sum(g > r * 1.1 and g > b * 1.2 for r, g, b in px) < 8:
            allowed = [0, 2, 3]
        for k in allowed:
            p = PALS[k]
            idx = [min(range(4), key=lambda i: dist(c, NES[p[i]])) for c in px]
            err = sum(dist(c, NES[p[i]]) for c, i in zip(px, idx))
            if best is None or err < best[0]:
                best = (err, k, idx)
        _, pal, idx = best
        n = tiles.setdefault(planes(idx), len(tiles))
        cells[tx, ty] = (n & 255, pal << 6 | n >> 8)
        t = Image.new("RGB", (8, 8)); t.putdata([NES[PALS[pal][i]] for i in idx])
        preview.paste(t, (tx*8, ty*8))
assert len(tiles) <= 1536, "stage has too many tiles"

nt = bytearray()
for screen_no in range(2):
    for ty in range(30):
        nt += bytes(cells.get((screen_no * 32 + tx, ty), (0, 0))[0] for tx in range(32))
    nt += bytes(64)
ex = bytes(cells[tx, ty][1] for tx in range(WIDTH // 8) for ty in range(4, 30))
cols = WIDTH // 8
Path("build/stage_chr.bin").write_bytes(b"".join(tiles).ljust(65536, b"\0"))
Path("build/stage_nt.bin").write_bytes(nt)
Path("build/stage_ex.bin").write_bytes(ex)
Path("build/stage.inc").write_text(
    f"STAGE_COLS = {cols}\nCAM_MAX = {WIDTH - 256}\n"
    + "stage_pal: .byte " + ",".join(str(c) for p in PALS for c in p) + "\n"
    + "col_lo: .byte " + ",".join(f"<(stage_ex+{c*26})" for c in range(cols)) + "\n"
    + "col_hi: .byte " + ",".join(f">(stage_ex+{c*26})" for c in range(cols)) + "\n")
preview.save("build/stage_preview.png")
preview.save(f"art/{name}_stage_preview.png")
print(f"{len(tiles)} stage tiles")
