#!/usr/bin/env python3
"""Fighter JSON + art/poses -> build/data.inc and build/sprites.bin (2 KB CHR banks)."""
import json
from pathlib import Path
from PIL import Image, ImageDraw

FIGHTERS = [json.loads(Path(f"data/fighters/{n}.json").read_text()) for n in ("kwon", "gaucho")]
BANK_SIZE = 64                  # 8x16 sprites in one 2 KB bank
FIRST_BANK = 32                 # sprite banks start after 64 KB of stage tiles
VALUE = {(0, 0, 0): 1, (0, 152, 0): 2, (248, 184, 120): 3, (248, 248, 248): 4,
         (128, 16, 0): 2, (252, 216, 168): 3}

# the gaucho's three colours: dark (outline, hat, boots, trousers), skin, white shirt
GAUCHO = {1: 1, 2: 1, 3: 2, 4: 3}

def load(pose):
    im = Image.open(f"art/poses/{pose:02d}.png").convert("RGBA")
    remap = GAUCHO if pose >= 200 else {v: v for v in VALUE.values()}
    return {(x, y): remap[VALUE[p[:3]]] for y in range(im.height) for x in range(im.width)
            for p in [im.getpixel((x, y))] if p[3]
            }, im.size

def head_x(px):
    xs = [x for (x, y), v in px.items() if y < 9 and v == 1]
    return sum(xs) / len(xs)


def band_x(px):     # for poses where a raised arm or leg is above the head
    xs = [x for (x, y), v in px.items() if v == 4]
    return sum(xs) / len(xs)

def tile(px, x0, y0, want):
    out = bytearray()
    for half in (0, 8):
        lo, hi = [], []
        for row in range(8):
            a = b = 0
            for col in range(8):
                v = px.get((x0 + col, y0 + half + row), 0)
                v = want.get(v, 0)
                a |= (v & 1) << (7 - col); b |= (v >> 1) << (7 - col)
            lo.append(a); hi.append(b)
        out += bytes(lo + hi)
    return bytes(out)

BODY, WHITE = {1: 1, 2: 2, 3: 3}, {4: 3}

def cut(px, h, origin):
    """Sprites for one pose. Each row and the headband start at their own left edge."""
    parts = []
    white = [(x, y) for (x, y), v in px.items() if v == 4]
    if white:
        x0, y0 = min(x for x, _ in white), min(y for _, y in white)
        for x in range(x0, max(x for x, _ in white) + 1, 8):
            parts.append((x - origin, y0 - h, tile(px, x, y0, WHITE), 1))
    top = h - 16 * ((h + 15) // 16)          # rows are aligned to the feet
    for y0 in range(top, h, 16):
        xs = [x for (x, y), v in px.items() if v != 4 and y0 <= y < y0 + 16]
        if not xs:
            continue
        for x in range(min(xs), max(xs) + 1, 8):
            t = tile(px, x, y0, BODY)
            if any(t):
                parts.append((x - origin, y0 - h, t, 0))
    return parts

def per_line(parts):
    return max(sum(dy <= line < dy + 16 for _, dy, _, _ in parts) for line in range(-64, 0))

# effects bank first: the original flame, travelling right
flame = Image.new("P", (16, 16), 0)
fd = ImageDraw.Draw(flame)
fd.polygon([(0, 8), (8, 2), (15, 8), (8, 13)], fill=3)
fd.ellipse([6, 4, 14, 11], fill=1)
fd.ellipse([9, 6, 12, 9], fill=2)
fpx = {(x, y): flame.getpixel((x, y)) for x in range(16) for y in range(16)}
banks = [[tile(fpx, 0, 0, BODY), tile(fpx, 8, 0, BODY)], []]

# selection cursor: a corner bracket and the pieces of "1P" / "2P"
def small(rows, fill=0):
    px = {(x, y): fill for x in range(8) for y in range(9) if fill}
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c != ".":
                px[x, y] = int(c)
    return tile(px, 0, 0, BODY)
corner = small(["22222222", "22222222", "22......", "22......", "22......", "22......", "22......", "22......"])
glyph = {"1": ["..3..", ".33..", "..3..", "..3..", "..3..", "..3..", ".333."],
         "2": [".333.", "3...3", "....3", "...3.", "..3..", ".3...", "33333"],
         "P": ["3333.", "3...3", "3...3", "3333.", "3....", "3....", "3...."]}
banks[0] += [corner] + [small(["11111111"] + ["1" + r.replace(".", "1") + "11" for r in glyph[c]], 1)
                        for c in "12P"]


def bolas(turn):
    im = Image.new("P", (16, 16), 0)
    d = ImageDraw.Draw(im)
    balls = [[(3, 3), (12, 4), (7, 12)], [(8, 2), (13, 11), (3, 10)]][turn]
    for x, y in balls:
        d.line([8, 8, x, y], fill=1)
    for x, y in balls:
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=1)
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=2)
        d.point((x - 1, y - 1), fill=3)
    return {(x, y): im.getpixel((x, y)) for x in range(16) for y in range(16)}
for turn in (0, 1):
    bpx = bolas(turn)
    banks[0] += [tile(bpx, 0, 0, BODY), tile(bpx, 8, 0, BODY)]

moves, info, special, chars = [], [], [], []
MOTIONS = [None, "qcf", "qcb", "dp", "charge_b_f", "charge_d_u"]
STANCES = ["stand", "crouch", "jump"]
SPECIAL_SIZE = len(STANCES) * 2 * len(MOTIONS) * 2
walk_f, walk_b, idle_c = [], [], []
for c, F in enumerate(FIGHTERS):
    anchors = json.loads(Path("art/poses/gaucho_anchors.json").read_text()) if F["id"] == "gaucho" else None
    first = len(info)
    names = list(F["frames"])
    # poses are anchored by the head (or hat), using idle's head-to-feet offset
    idle_pose = F["frames"]["idle"]["pose"]
    idle_px, (_, idle_h) = load(idle_pose)
    feet = [x for (x, y) in idle_px if y >= idle_h - 3]
    mid_feet = (min(feet) + max(feet)) / 2
    for name in names:
        fr = F["frames"][name]
        px, (w, h) = load(fr["pose"])
        if anchors:
            origin = round(anchors[str(fr["pose"])] + mid_feet - anchors[str(idle_pose)])
        elif fr.get("anchor") == "band":
            origin = round(band_x(px) + mid_feet - band_x(idle_px))
        else:
            origin = round(head_x(px) + mid_feet - head_x(idle_px))
        if fr.get("flip"):
            px = {(2 * origin - 1 - x, y): v for (x, y), v in px.items()}
        parts = cut(px, h, origin)
        if len(banks) == 1 or len(set(banks[-1]) | {p[2] for p in parts}) > BANK_SIZE:
            banks.append([])
        bank = banks[-1]
        meta = []
        for dx, dy, t, layer in parts:
            if t not in bank:
                bank.append(t)
            meta.append((dx, dy, bank.index(t) * 2, layer))
        hit = [0, 0, 0, 0]
        if "hit" in fr:
            hit = fr["hit"]
        elif fr.get("attack"):                      # box around the furthest point reached
            far = max(x for x, _ in px)
            ys = [y for x, y in px if x >= far - 2]
            height = h - round(sum(ys) / len(ys))
            hit = [far - origin - 12, max(height - 6, 0), 13, 12]
        info.append(dict(bank=FIRST_BANK + len(banks) - 1, meta=meta, hit=hit,
                         hurt=F["hurt_boxes"][fr["hurt"]]))
        print(f"{F['id']:6} {name:9} {len(meta):2} sprites, {per_line(parts)} per line")
    frame = lambda n: first + names.index(n)

    own = [0] * SPECIAL_SIZE
    for m, mv in F["moves"].items():
        moves.append(dict(mv, steps=[(frame(f), t) for f, t in mv["steps"]]))
        inp = mv["input"]
        for stance in ([inp["stance"]] if "stance" in inp else ["stand", "crouch"]):
            slot = STANCES.index(stance) * 2 + "AB".index(inp["button"])
            slot = (slot * len(MOTIONS) + MOTIONS.index(inp.get("motion"))) * 2
            slot += ("weak", "strong").index(inp["strength"])
            assert not own[slot], f"two moves share the input of {m}"
            own[slot] = len(moves)
    walk_f += [frame(n) for n in F["walk_forward"]]
    walk_b += [frame(n) for n in F["walk_back"]]
    idle_c += [frame(n) for n in F["idle_cycle"]]
    chars.append(dict(idle=frame("idle"), jump=frame("jump"), crouch=frame("crouch"), block=frame("block"),
                      cblock=frame("cblock"), spec=c * SPECIAL_SIZE, cyc=c * 4, icyc=c * 8,
                      walkl=int(F["walk_speed"] * 256) & 255, walkh=int(F["walk_speed"] * 256) >> 8,
                      jvl=int(F["jump_velocity"] * 256) & 255, jvh=int(F["jump_velocity"] * 256) >> 8,
                      cup=int(any(v["input"].get("motion") == "charge_d_u" for v in F["moves"].values()))))
    special += own
assert len(info) < 256 and len(moves) < 128

data = b"".join(b"".join(b).ljust(2048, b"\0") for b in banks)
assert len(data) <= 65536, "too many sprite banks"
Path("build/sprites.bin").write_bytes(data.ljust(65536, b"\0"))
out = []
def table(label, values):
    values = [str(v & 255) if isinstance(v, int) else v for v in values]
    for i in range(0, len(values) or 1, 16):
        out.append((f"{label}: " if i == 0 else "  ") + ".byte " + ",".join(values[i:i + 16]))

F = FIGHTERS[0]
out.append(f"GRAV = {int(F['gravity'] * 256)}")
out += [f"HOLD_TICKS = {F.get('hold_ticks', 8)}", f"HEALTH = {F['health']}",
        f"WINDOW = {F.get('motion_window', 10)}",
        f"CHARGE_WINDOW = {F.get('charge_window', 16)}", f"BUTTON_WINDOW = {F.get('button_window', 24)}", f"CHARGE = {F.get('charge_ticks', 40)}"]
for key in chars[0]:
    table(f"c_{key}", [c[key] for c in chars])
table("special", special)
table("walk_forward", walk_f)
table("walk_back", walk_b)
table("idle_cycle", idle_c)
table("move_sfx", [1 if m["input"]["button"] == "A" else 2 for m in moves])
table("move_damage", [m["damage"] for m in moves])
table("move_air", [int(m["input"].get("stance") == "jump") for m in moves])
for i, m in enumerate(moves):
    table(f"move{i}", [v for step in m["steps"] for v in step] + [255])
table("move_lo", [f"<move{i}" for i in range(len(moves))])
table("move_hi", [f">move{i}" for i in range(len(moves))])
pr = [m.get("projectile") for m in moves]
table("proj_has", [int(bool(p)) for p in pr])
table("proj_spd_lo", [int(p["speed"] * 256) if p else 0 for p in pr])
table("proj_spd_hi", [int(p["speed"] * 256) >> 8 if p else 0 for p in pr])
for j, axis in enumerate("xy"):
    table(f"proj_at_{axis}", [p["spawn"][j] if p else 0 for p in pr])
for j, axis in enumerate("xywh"):
    table(f"proj_b{axis}", [p["box"][j] if p else 0 for p in pr])
fl = [m.get("flight", {}) for m in moves]
table("fly_from", [f["from"] * 2 if f else 255 for f in fl])       # as a stepi value
table("fly_until", [f.get("until", 0) * 2 for f in fl])            # hover ends here
table("fly_height", [f.get("height", 0) for f in fl])
for axis in ("vx", "vy"):
    table(f"fly_{axis}l", [int(f.get(axis, 0) * 256) for f in fl])
    table(f"fly_{axis}h", [int(f.get(axis, 0) * 256) >> 8 for f in fl])
table("proj_tiles", [1, 3, 1, 3, 13, 15, 17, 19])          # slot 2 = $1000: odd tile numbers
for kind in ("hurt", "hit"):
    for j, axis in enumerate("xywh"):
        table(f"{kind}_{axis}", [f[kind][j] for f in info])
table("frame_bank", [f["bank"] for f in info])
for i, f in enumerate(info):
    table(f"meta{i}", [len(f["meta"])] + [v for p in f["meta"] for v in p])
table("meta_lo", [f"<meta{i}" for i in range(len(info))])
table("meta_hi", [f">meta{i}" for i in range(len(info))])
Path("build/data.inc").write_text("\n".join(out) + "\n")
print(f"{len(banks)} sprite banks of 32")
