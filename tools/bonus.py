"""The bonus stage: a fusca on a parking lot, as a twelfth stage. Called by tools/stage.py.

The car is part of the stage's picture, 20x8 tiles from stage column 16, row 18. Each of its four
states has its own 4 KB tile bank with the same tile numbers, so breaking it only rewrites
ExRAM. Writes build/bonus_chr.bin (8 banks from FIRST_BANK), build/bonus_car.bin (the four
states' ExRAM bytes) and the stage's data for stages.inc."""
from pathlib import Path
import numpy as np
from PIL import Image

FIRST_BANK = 53                     # 53..56 the parking lot, 57..60 the four cars
CAR_BANK = FIRST_BANK + 4
X0, Y0, W, H = 16, 18, 20, 8        # the car's place, in tiles
WIDTH = 160                         # of the car itself, inside those 20 tiles
BANDS = (0, 320, 630, 940, 1290)    # the four cars' rows in the art
HUD = [0x0F, 0x06, 0x16, 0x28]
GREEN = [0x0F, 0x0A, 0x1A, 0x2A]    # what set 3 turns into below the bars
SETS = [[0x0F, 0x12, 0x21, 0x30], [0x0F, 0x00, 0x10, 0x30], GREEN, [0x0F, 0x06, 0x16, 0x27]]


def cars():
    """-> the four states as (64x160 pixels, mask of the car)."""
    art = Image.open("art/prompts/bonus/fusca.png").convert("RGB")
    a = np.array(art, int)
    solid = ~((a[..., 0] > 170) & (a[..., 2] > 170) & (a[..., 1] < 100))
    left = right = None
    out = []
    for top, bottom in zip(BANDS, BANDS[1:]):
        ys, xs = np.nonzero(solid[top:bottom])
        if left is None:                    # the whole car sets the scale and the place
            left, right = xs.min(), xs.max() + 1
            k = (right - left) / (WIDTH - 16)
        floor = top + ys.max() + 1
        box = (left, floor - round(H * 8 * k), left + round(W * 8 * k), floor)
        small = np.array(art.crop(box).resize((W * 8, H * 8), Image.NEAREST), int)
        mask = ~((small[..., 0] > 170) & (small[..., 2] > 170) & (small[..., 1] < 100))
        out.append((small, mask))
    return out


def build(number, seen, planes):
    """-> (lines for stages.inc, palettes, bar colour, split, above, below)"""
    title = Path("build/title_chr.bin")
    assert not title.exists() or not any(title.read_bytes()[4096:]), "the title needs banks 49, 50 back"
    rgb = {c: np.array(seen[c], float) for p in SETS for c in p}
    lot = Image.open("art/prompts/bonus/background.png").convert("RGB").resize((400, 208), Image.NEAREST)
    full = np.zeros((240, 400, 3), int)
    full[32:] = np.array(lot, int)

    def tile(px, allowed):
        """-> (palette, its 64 colour numbers)"""
        best = None
        for k in allowed:
            cols = np.array([rgb[c] for c in SETS[k]])
            far = (((px.reshape(64, 1, 3) - cols) ** 2) * (2, 4, 3)).sum(-1)
            err = far.min(1).sum()
            if best is None or err < best[0]:
                best = err, k, tuple(int(i) for i in far.argmin(1))
        return best[1], best[2]

    numbers, cells = {}, {}
    car_area = lambda x, y: X0 <= x < X0 + W and Y0 <= y < Y0 + H
    for y in range(4, 30):
        for x in range(50):
            if car_area(x, y):
                continue
            k, idx = tile(full[y*8:y*8+8, x*8:x*8+8], range(4))
            n = numbers.setdefault(idx, len(numbers))
            cells[x, y] = (n & 255, k << 6 | FIRST_BANK + (n >> 8))
    assert len(numbers) <= 1024, "the parking lot has too many tiles"

    lot_cells, tiles = dict(cells), list(numbers)
    chr_data = bytearray(b"".join(planes(t) for t in numbers).ljust(4 * 4096, b"\0"))
    states, preview = bytearray(), Image.new("RGB", (400, 4 * 244))
    for s, (car, mask) in enumerate(cars()):
        bank = bytearray()
        shown = np.zeros((240, 400, 3), np.uint8)
        for (x, y), (low, ex) in lot_cells.items():
            idx = tiles[((ex & 63) - FIRST_BANK) << 8 | low]
            shown[y*8:y*8+8, x*8:x*8+8] = np.array([seen[SETS[ex >> 6][i]] for i in idx]).reshape(8, 8, 3)
        for ty in range(H):
            for tx in range(W):
                m = mask[ty*8:ty*8+8, tx*8:tx*8+8]
                px = full[(Y0+ty)*8:(Y0+ty)*8+8, (X0+tx)*8:(X0+tx)*8+8].copy()
                px[m] = car[ty*8:ty*8+8, tx*8:tx*8+8][m]
                k, idx = tile(px, (0, 1) if m.sum() > 6 else range(4))
                bank += planes(idx)
                states.append(k << 6 | CAR_BANK + s)
                cells.setdefault((X0+tx, Y0+ty), (ty * W + tx, k << 6 | CAR_BANK))
                shown[(Y0+ty)*8:(Y0+ty)*8+8, (X0+tx)*8:(X0+tx)*8+8] = np.array(
                    [seen[SETS[k][i]] for i in idx]).reshape(8, 8, 3)
        chr_data += bank.ljust(4096, b"\0")
        preview.paste(Image.fromarray(shown), (0, s * 244))
    nt = bytearray()
    for screen_no in range(2):
        for ty in range(30):
            nt += bytes(cells.get((screen_no * 32 + tx, ty), (0, 0))[0] for tx in range(32))
        nt += bytes(64)
    ex = bytes(cells[x, y][1] for x in range(50) for y in range(4, 30))
    Path("build/bonus_chr.bin").write_bytes(chr_data)
    Path("build/bonus_car.bin").write_bytes(states)
    Path("build/stage_bonus_nt.bin").write_bytes(nt)
    Path("build/stage_bonus_ex.bin").write_bytes(ex)
    preview.save("art/bonus_preview.png")
    lines = [f".segment \"STAGES{number // 4}\"", ".align 256",
             f"stage{number}_nt: .incbin \"build/stage_bonus_nt.bin\"",
             f"stage{number}_ex: .incbin \"build/stage_bonus_ex.bin\"",
             f"stage{number}_lo: .byte " + ",".join(f"<(stage{number}_ex+{c*26})" for c in range(50)),
             f"stage{number}_hi: .byte " + ",".join(f">(stage{number}_ex+{c*26})" for c in range(50))]
    pals = ",".join(str(c) for p in SETS[:2] + [HUD] + SETS[3:] for c in p)
    print(f"bonus stage: {len(numbers)} tiles")
    return lines, pals, "3", 1, HUD[1:], GREEN[1:]


# ---- the tile breaking stage: a stack of roof tiles in a temple yard --------------------------
TX, TY, TW, TH = 22, 20, 10, 6                  # the stack's place, in tiles
T_LOT = 61                                      # banks 61, 62: the yard
T_STATES = (56, 63, 49, 50)                     # one bank for each state of the stack
T_BANDS = (0, 350, 680, 1040, 1290)
T_SETS = [[0x0F, 0x12, 0x25, 0x30], [0x0F, 0x00, 0x10, 0x30], GREEN, [0x0F, 0x17, 0x27, 0x37]]


def stacks():
    """-> the four states as (pixels, mask), TH x TW tiles each"""
    art = Image.open("art/prompts/bonus/tiles.png").convert("RGB")
    a = np.array(art, int)
    solid = ~((a[..., 0] > 170) & (a[..., 2] > 170) & (a[..., 1] < 100))
    _, xs = np.nonzero(solid[:T_BANDS[-1]])
    k = (xs.max() + 1 - xs.min()) / (TW * 8 - 4)
    left = int(xs.min() - 2 * k)
    out = []
    for top, bottom in zip(T_BANDS, T_BANDS[1:]):
        floor = top + np.nonzero(solid[top:bottom])[0].max() + 1
        box = (left, floor - round(TH * 8 * k), left + round(TW * 8 * k), floor)
        small = np.array(art.crop(box).resize((TW * 8, TH * 8), Image.NEAREST), int)
        mask = ~((small[..., 0] > 170) & (small[..., 2] > 170) & (small[..., 1] < 100))
        mask[:max(0, round((top - box[1]) / k))] = False       # that is the frame above
        out.append((small, mask))
    return out


def build_tiles(number, seen, planes):
    """As build(). Call it after build(): bank 56 is inside that one's graphics."""
    rgb = {c: np.array(seen[c], float) for p in T_SETS for c in p}
    yard = Image.open("art/prompts/bonus/japanese_temple_bg.png").convert("RGB").resize((400, 208), Image.NEAREST)
    full = np.zeros((240, 400, 3), int)
    full[32:] = np.array(yard, int)

    def tile(px, allowed=range(4)):
        best = None
        for k in allowed:
            cols = np.array([rgb[c] for c in T_SETS[k]])
            far = (((px.reshape(64, 1, 3) - cols) ** 2) * (2, 4, 3)).sum(-1)
            err = far.min(1).sum()
            if best is None or err < best[0]:
                best = err, k, tuple(int(i) for i in far.argmin(1))
        return best[1], best[2]

    where = {(x, y): tile(full[y*8:y*8+8, x*8:x*8+8]) for y in range(4, 30) for x in range(50)
             if not (TX <= x < TX + TW and TY <= y < TY + TH)}
    count = {}
    for _, idx in where.values():
        count[idx] = count.get(idx, 0) + 1
    order = sorted(count, key=lambda t: -count[t])
    keep = order[:512]                          # two banks: the rarest become their nearest
    numbers = {t: n for n, t in enumerate(keep)}
    patterns = np.array(keep)
    cells = {}
    for place, (k, idx) in where.items():
        if idx not in numbers:
            cols = np.array([rgb[c] for c in T_SETS[k]])
            far = ((cols[patterns] - cols[np.array(idx)]) ** 2 * (2, 4, 3)).sum((1, 2))
            n = int(far.argmin())
        else:
            n = numbers[idx]
        cells[place] = (n & 255, k << 6 | T_LOT + (n >> 8))
    lot_chr = b"".join(planes(t) for t in keep).ljust(2 * 4096, b"\0")

    states, banks, shown = bytearray(), [], []
    for s, (art, mask) in enumerate(stacks()):
        bank = bytearray()
        for ty in range(TH):
            for tx in range(TW):
                m = mask[ty*8:ty*8+8, tx*8:tx*8+8]
                px = full[(TY+ty)*8:(TY+ty)*8+8, (TX+tx)*8:(TX+tx)*8+8].copy()
                px[m] = art[ty*8:ty*8+8, tx*8:tx*8+8][m]
                k, idx = tile(px, (3, 1) if m.sum() > 6 else range(4))
                bank += planes(idx)
                states.append(k << 6 | T_STATES[s])
                cells.setdefault((TX+tx, TY+ty), (ty * TW + tx, k << 6 | T_STATES[0]))
        banks.append(bytes(bank).ljust(4096, b"\0"))

    car_chr = bytearray(Path("build/bonus_chr.bin").read_bytes())
    at = (T_STATES[0] - FIRST_BANK) * 4096
    assert not any(car_chr[at:at + 4096]), "the parking lot has grown into the tile stage's bank"
    car_chr[at:at + 4096] = banks[0]
    Path("build/bonus_chr.bin").write_bytes(car_chr)
    Path("build/tiles_chr.bin").write_bytes(lot_chr + banks[1])         # banks 61..63
    Path("build/tiles_title.bin").write_bytes(banks[2] + banks[3])      # banks 49, 50
    Path("build/tiles_states.bin").write_bytes(states)

    preview = Image.new("RGB", (400, 4 * 244))
    for s in range(4):
        img = np.zeros((240, 400, 3), np.uint8)
        for (x, y), (low, ex) in cells.items():
            in_stack = TX <= x < TX + TW and TY <= y < TY + TH
            if in_stack:
                data = banks[s][low * 16:low * 16 + 16]
                k = states[s * TW * TH + low] >> 6
            else:
                n = (ex & 63) - T_LOT << 8 | low
                data = lot_chr[n * 16:n * 16 + 16]
                k = ex >> 6
            for row in range(8):
                for col in range(8):
                    c = (data[row] >> 7 - col & 1) | (data[row + 8] >> 7 - col & 1) << 1
                    img[y*8+row, x*8+col] = seen[T_SETS[k][c]]
        preview.paste(Image.fromarray(img), (0, s * 244))
    preview.save("art/tiles_preview.png")

    nt = bytearray()
    for screen_no in range(2):
        for ty in range(30):
            nt += bytes(cells.get((screen_no * 32 + tx, ty), (0, 0))[0] for tx in range(32))
        nt += bytes(64)
    ex = bytes(cells[x, y][1] for x in range(50) for y in range(4, 30))
    Path("build/stage_tiles_nt.bin").write_bytes(nt)
    Path("build/stage_tiles_ex.bin").write_bytes(ex)
    lines = [".segment \"META2\"", ".align 256",
             f"stage{number}_nt: .incbin \"build/stage_tiles_nt.bin\"",
             f"stage{number}_ex: .incbin \"build/stage_tiles_ex.bin\"",
             f"stage{number}_lo: .byte " + ",".join(f"<(stage{number}_ex+{c*26})" for c in range(50)),
             f"stage{number}_hi: .byte " + ",".join(f">(stage{number}_ex+{c*26})" for c in range(50))]
    pals = ",".join(str(c) for p in T_SETS[:2] + [HUD] + T_SETS[3:] for c in p)
    print(f"tile stage: {len(count)} tiles, {len(keep)} kept")
    return lines, pals, "3", 1, HUD[1:], GREEN[1:]
