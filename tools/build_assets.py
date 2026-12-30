#!/usr/bin/env python3
"""Fighter JSON + art/poses -> build/data.inc and build/sprites.bin (2 KB CHR banks)."""
import json
from pathlib import Path
from PIL import Image, ImageDraw

from voicelist import voice_of
FIGHTERS = [json.loads(Path(f"data/fighters/{n}.json").read_text()) for n in ("kwon", "gaucho", "cosplayer", "capoeira", "indigena", "trucker", "spy", "fighter", "president", "billionaire", "puton")]
BANK_SIZE = 64                  # 8x16 sprites in one 2 KB bank
FIRST_BANK = 128                # sprite banks start after 256 KB of background tiles
SPRITE_BYTES = 262144        # banks 128..255
VALUE = {(0, 0, 0): 1, (0, 152, 0): 2, (248, 184, 120): 3, (248, 248, 248): 4,
         (128, 16, 0): 2, (252, 216, 168): 3,
         (252, 168, 100): 2, (240, 240, 240): 3, (216, 40, 0): 4, (0, 168, 0): 5, (188, 188, 188): 6}   # the cut fighters'

# the gaucho's three colours: dark (outline, hat, boots, trousers), skin, white shirt
GAUCHO = {1: 1, 2: 1, 3: 2, 4: 3}

def load(pose):
    im = Image.open(f"art/poses/{pose:02d}.png").convert("RGBA")
    remap = GAUCHO if 200 <= pose < 300 else {v: v for v in VALUE.values()}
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

BODY, WHITE = {1: 1, 2: 2, 3: 3}, {4: 3, 6: 2}

def squeeze(px, h, top, under):
    """Saves a sprite where a row of sprites is only one or two pixels too wide, without
    cutting the edge off: every line that sticks out closes up by a pixel further in, at a
    gap or inside a run of one colour, so its outline moves inward whole."""
    out = dict(px)
    for y0 in range(top, h, 16):
        xs = [x for (x, y), v in out.items() if v and (under or v not in (4, 6)) and y0 <= y < y0 + 16]
        if not xs:
            continue
        lo, hi = min(xs), max(xs)
        extra = (hi - lo + 1) % 8
        if not 1 <= extra <= 2 or hi - lo < 8:
            continue
        options = []
        for left in range(extra + 1):               # how many columns to take from each side
            new, cost = {}, 0
            for y in range(y0, min(y0 + 16, h)):
                line = {x: v for (x, yy), v in out.items() if yy == y and v}
                for side, limit in ((1, lo + left), (-1, -(hi - (extra - left)))):
                    line = {side * x: v for x, v in line.items()}      # always trim the low end
                    while line and min(line) < limit:
                        first, last = min(line), max(line)
                        runs = [(line.get(c, 0) == 0 and 0 or 1 if line.get(c, 0) != 1 else 2, c - first, c)
                                for c in range(first, last) if line.get(c, 0) == line.get(c + 1, 0)]
                        if runs:
                            c = min(runs)[2]
                            cost += 1 + 2 * (min(runs)[0] == 2)
                        else:                       # nothing repeats: a pixel inside the edge goes
                            c = min(first + 1, last)
                            cost += 8
                        line = {x + (x < c): v for x, v in line.items() if x != c}
                    line = {side * x: v for x, v in line.items()}
                new.update({(x, y): v for x, v in line.items()})
            options.append((cost, left, new))
        best = min(options, key=lambda o: o[:2])[2]
        out = {k: v for k, v in out.items() if not y0 <= k[1] < y0 + 16}
        out.update(best)
    return out

def cut_dyed(px, h, origin):
    """Two garment colours: each 8x16 sprite takes the body or the trouser palette."""
    best = None
    crown = min(y for _, y in px) + 10           # green up here is the headband: it counts for more
    for shift in range(16):                  # slide the rows to where the two mix least
        parts, wrong = [], 0
        full, px = px, squeeze(px, h, h - 16 * ((h + 15) // 16) - shift, False)
        for y0 in range(h - 16 * ((h + 15) // 16) - shift, h, 16):
            xs = [x for (x, y) in px if y0 <= y < y0 + 16]
            if not xs:
                continue
            for x in range(min(xs), max(xs) + 1, 8):
                cell = [px.get((x + i, y0 + j)) for i in range(8) for j in range(16)]
                white, green = cell.count(3), cell.count(5)
                green += 7 * sum(px.get((x + i, y)) == 5 for i in range(8)
                                 for y in range(y0, min(y0 + 16, crown)))
                t = tile(px, x, y0, {1: 1, 2: 2, 3: 3, 5: 3})
                if any(t):
                    parts.append((x - origin, y0 - h, t, int(green > white)))
                    wrong += min(white, green)
        px = full
        score = wrong + len(parts)
        if best is None or score < best[0]:
            best = score, parts
    return best[1]

def cut(px, h, origin, under=False):
    """Sprites for one pose. Each row and the headband start at their own left edge."""
    parts = []
    white = [(x, y) for (x, y), v in px.items() if v in (4, 6)]
    if white and under:
        # the bosses' hair, tie and blade can be anywhere in the figure: as many rows as needed
        left = dict(px)
        while white:
            y0 = min(y for _, y in white)
            row = [(x, y) for x, y in white if y < y0 + 16]
            x = min(x for x, _ in row)
            while x <= max(x for x, _ in row):
                t = tile(left, x, y0, WHITE)
                if any(t):
                    parts.append((x - origin, y0 - h, t, 1))
                x += 8
            white = [p for p in white if p[1] >= y0 + 16]
        # a blade is only in this layer: without it and its outline the body needs fewer sprites
        blade = {p for p, v in px.items() if v == 6}
        def near(p, values):
            return any(px.get((p[0] + i, p[1] + j)) in values for i in (-1, 0, 1) for j in (-1, 0, 1))
        px = {p: v for p, v in px.items()
              if not (p in blade and not near(p, (2, 3))) and not (v == 1 and near(p, (6,)) and not near(p, (2, 3, 4)))}
    elif white:
        x0, y0 = min(x for x, _ in white), min(y for _, y in white)
        for x in range(x0, max(x for x, _ in white) + 1, 8):
            parts.append((x - origin, y0 - h, tile(px, x, y0, WHITE), 1))
    top = h - 16 * ((h + 15) // 16)          # rows are aligned to the feet
    px = squeeze(px, h, top, under)
    body = {1: 1, 2: 2, 3: 3, 4: 1, 6: 3} if under else BODY
    for y0 in range(top, h, 16):
        xs = [x for (x, y), v in px.items() if (v not in (4, 6) or under) and y0 <= y < y0 + 16]
        if not xs:
            continue
        for x in range(min(xs), max(xs) + 1, 8):
            t = tile(px, x, y0, body)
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
CUT = {n: json.loads(Path(f"art/poses/{n}.json").read_text())
       for n in ("cosplayer", "capoeira", "indigena", "trucker", "spy", "fighter", "president", "billionaire", "puton")}
for orb in [o for c in CUT.values() for o in c["orbs"]]:
    opx = {(x, y): orb[y][x] for x in range(16) for y in range(16)}
    banks[0] += [tile(opx, 0, 0, BODY), tile(opx, 8, 0, BODY)]
# the star of a dizzy head, in the fighter's light colour
star = ["...33...", "...33...", ".333333.", "..3333..", "..3333..", ".33..33.", "........"]
STAR_TILE = len(banks[0]) * 2 + 1
banks[0] += [small(star)]
assert len(banks[0]) <= BANK_SIZE, "effects bank is full"

moves, infos, special, chars = [], [], [], []
voices = []      # the voice each move shouts, or 0 (tools/voicelist.py)
glow = []        # moves during which the fighter shines purple: Puton's flying ram
MOTIONS = [None, "qcf", "qcb", "dp", "charge_b_f", "charge_d_u", "mash"]
STANCES = ["stand", "crouch", "jump"]
SPECIAL_SIZE = len(STANCES) * 2 * len(MOTIONS) * 2
walk_f, walk_b, idle_c = [], [], []
for c, F in enumerate(FIGHTERS):
    anchors = None
    if F["id"] == "gaucho":
        anchors = json.loads(Path("art/poses/gaucho_anchors.json").read_text())
    elif F["id"] in CUT:
        anchors = CUT[F["id"]]["anchors"]
    names = list(F["frames"])
    index, info = [], []
    # poses are anchored by the head (or hat), using idle's head-to-feet offset
    idle_pose = F["frames"]["idle"]["pose"]
    idle_px, (_, idle_h) = load(idle_pose)
    feet = [x for (x, y) in idle_px if y >= idle_h - 3]
    mid_feet = (min(feet) + max(feet)) / 2
    for name in names:
        fr = F["frames"][name]
        px, (w, h) = load(fr["pose"])
        if fr.get("feet"):            # breathing and victory: the feet stay put
            low = [x for (x, y) in px if y >= h - 3]
            origin = round((min(low) + max(low)) / 2)
        elif fr.get("center"):          # lying and victory poses: no head to go by
            origin = w // 2
        elif anchors:
            origin = round(anchors[str(fr["pose"])] + mid_feet - anchors[str(idle_pose)])
        elif fr.get("anchor") == "band":
            origin = round(band_x(px) + mid_feet - band_x(idle_px))
        else:
            origin = round(head_x(px) + mid_feet - head_x(idle_px))
        if fr.get("flip"):
            px = {(2 * origin - 1 - x, y): v for (x, y), v in px.items()}
        if F["id"] == "capoeira":
            parts = cut_dyed(px, h, origin)
        else:
            parts = cut(px, h, origin, under=fr["pose"] >= 300)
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
            # back past the limb too, so a body close in is not missed; "reach_bonus"
            # lengthens the fighters whose drawn limbs are short
            hit = [far - origin - 18, max(height - 7, 0), 19 + fr.get("reach", 0) + F.get("reach_bonus", 0), 14]
        entry = dict(bank=FIRST_BANK + len(banks) - 1, meta=meta, hit=hit, hurt=F["hurt_boxes"][fr["hurt"]])
        if entry not in info:
            info.append(entry)
        index.append(info.index(entry))
        print(f"{F['id']:6} {name:9} {len(meta):2} sprites, {per_line(parts)} per line")
    assert len(info) < 255, "too many frames for one fighter"
    infos.append(info)
    frame = lambda n: index[names.index(n)]

    own = [0] * SPECIAL_SIZE
    for m, mv in F["moves"].items():
        voices.append(voice_of(F["id"], m))
        glow.append(int(F["id"] == "puton" and m.startswith("ram_")))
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
                      cblock=frame("cblock"), specl=f"<(special+{c * SPECIAL_SIZE})", spech=f">(special+{c * SPECIAL_SIZE})", cyc=c * 4, icyc=c * 8,
                      walkl=int(F["walk_speed"] * 256) & 255, walkh=int(F["walk_speed"] * 256) >> 8,
                      jvl=int(F["jump_velocity"] * 256) & 255, jvh=int(F["jump_velocity"] * 256) >> 8,
                      air=frame("hit_air"), down=frame("down"), getup=frame("getup"),
                      wina=frame("win_a"), winb=frame("win_b"),
                      infl=f"<info{c}", infh=f">info{c}",
                      cup=int(any(v["input"].get("motion") == "charge_d_u" for v in F["moves"].values()))))
    special += own
assert len(moves) < 256                 # a move number is one byte

data = b"".join(b"".join(b).ljust(2048, b"\0") for b in banks)
assert len(data) <= SPRITE_BYTES, "too many sprite banks"
Path("build/sprites.bin").write_bytes(data.ljust(SPRITE_BYTES, b"\0"))
out = []
def table(label, values):
    values = [str(v & 255) if isinstance(v, int) else v for v in values]
    for i in range(0, len(values) or 1, 16):
        out.append((f"{label}: " if i == 0 else "  ") + ".byte " + ",".join(values[i:i + 16]))

F = FIGHTERS[0]
out += [f"NUM_CHARS = {len(FIGHTERS)}", f"EFFECTS_BANK = {FIRST_BANK}", f"STAR_TILE = {STAR_TILE}"]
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
table("move_voice", voices)
table("move_chip", [max(1, m["damage"] // 4) if m["input"].get("motion") else 0 for m in moves])
def script(m):
    i = m["input"]
    return "SC_" + {"qcf": "QCF", "qcb": "QCB", "dp": "DP", "charge_b_f": "BF", "charge_d_u": "DU", "mash": "MASH"}[i["motion"]] + "_" + i["button"]
roles = {r: [] for r in ("shot", "rise", "rush", "close")}     # for the computer opponent
for F in FIGHTERS:
    mine = {}
    for m in F["moves"].values():
        i = m["input"]
        if not i.get("motion") or i["strength"] != "weak":
            continue
        role = ("shot" if "projectile" in m else "close" if i["motion"] == "mash"
                else "rise" if m.get("flight", {}).get("vy") else "rush")
        mine[role] = script(m)
    for r in roles:
        roles[r].append(mine.get(r, 0))
out.append('.pushseg\n.segment "LOGO"')   # read by the computer player, which lives there
for r, values in roles.items():
    table(f"cpu_{r}", values)
out.append(".popseg")
table("move_knock", [int(bool(m["input"].get("motion")) and m["input"]["strength"] == "strong") for m in moves])
table("move_glow", glow)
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
for k in (0, 1):                                  # steps at which a move may hit again
    table(f"rehit{k}", [m["rehit"][k] * 2 if "rehit" in m else 255 for m in moves])
table("fly_from", [f["from"] * 2 if f else 255 for f in fl])       # as a stepi value
table("fly_until", [f.get("until", 0) * 2 for f in fl])            # hover ends here
table("fly_height", [f.get("height", 0) for f in fl])
for axis in ("vx", "vy"):
    table(f"fly_{axis}l", [int(f.get(axis, 0) * 256) for f in fl])
    table(f"fly_{axis}h", [int(f.get(axis, 0) * 256) >> 8 for f in fl])
table("proj_tiles", [1, 3, 1, 3, 13, 15, 17, 19, 21, 23, 25, 27,
                     29, 31, 33, 35, 37, 39, 41, 43,
                     1, 3, 1, 3, 45, 47, 49, 51, 53, 55, 57, 59]
                     + [1, 3] * 6)       # the bosses throw nothing   # slot 2 = $1000: odd tile numbers
for c, info in enumerate(infos):   # hurt x y w h, hit x y w h, bank, sprite list
    for i, e in enumerate(info):
        table(f"info{c}" if not i else f"info{c}_{i}",
              e["hurt"] + e["hit"] + [e["bank"], f"<meta{c}_{i}", f">meta{c}_{i}"])
data_lines, out = out, []               # the sprite lists live in their own banks
for c, info in enumerate(infos):
    if c in (0, 8):                     # main.s maps the second bank from the first boss on
        out.append(f'.segment "{"META2" if c else "META"}"')
    for i, e in enumerate(info):
        table(f"meta{c}_{i}", [len(e["meta"])] + [v for p in e["meta"] for v in p])
Path("build/meta.inc").write_text("\n".join(out) + "\n")
Path("build/data.inc").write_text("\n".join(data_lines) + "\n")
print(f"{len(banks)} sprite banks of 64, {sum(map(len, infos))} frames, {len(moves)} moves")
