"""A stage as the NES sees it: 400x240 NES colour numbers, four colour sets, one set per 8x8 square.
No Qt in here, so it can be tested on its own."""
import json
import shutil
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
W, H, BLACK = 400, 240, 0x0F
FIRST_ROW = 4                 # rows of squares 0-3 hold the health bars
HIDDEN_FROM = 232             # lines an NTSC screen never shows
TILE_LIMIT = 1024
HUD_SET = 2                   # set 3 (counted from 0) belongs to the bars
# codes that are just more black (and $0D, which upsets televisions)
USABLE_CODES = [c for c in range(64) if c not in (0x0D, 0x0E, 0x0F, 0x1D, 0x1E, 0x1F, 0x2E, 0x2F, 0x3E, 0x3F)]


class Stage:
    def __init__(self, name, root=ROOT):
        self.name, self.root = name, Path(root)
        info_file = self.root / "build/stage_colours.json"
        if not info_file.exists():
            raise FileNotFoundError("Run 'make' once in the game folder first (build/stage_colours.json).")
        info = json.loads(info_file.read_text())
        self.rgb = np.array(info["colours"], int)
        self.hud_tiles = {bytes(t) for t in info["hud_tiles"]}    # the bars need tiles too
        stage = info["stages"][name]
        self.sets = [list(s) for s in stage["sets"]]
        self.split = stage["split"]
        self.hud = list(stage["hud"])
        self.bar = stage["bar"]                    # which colour of the bars' set is their yellow
        painted = self.root / f"art/redraw/{name}.png"
        self.source = painted if painted.exists() else self.root / f"art/{name}_stage_preview.png"
        self.codes = self.read(self.source)
        self.cells = np.full((H // 8, W // 8), -1)  # set of each square, -1: none fits
        self.refit()
        self.undo_stack, self.redo_stack = [], []
        self.dirty = False

    # ---- colours ----
    def read(self, path):
        im = Image.open(path).convert("RGB").resize((W, H), Image.NEAREST)
        a = np.array(im, int)
        # several numbers look alike: prefer black, then the colours this stage already uses
        order = [BLACK] + [c for s in self.sets for c in s] + USABLE_CODES
        order = list(dict.fromkeys(order))
        table = self.rgb[order]
        nearest = (((a[:, :, None] - table) ** 2) * [2, 4, 3]).sum(-1).argmin(-1)
        return np.array(order)[nearest]

    def colours_of(self, k):
        """The colours a square using set k may show: black and three (two beside the bars)."""
        colours = [BLACK] + self.sets[k]
        if k == HUD_SET and not self.split:
            colours = [BLACK] + [c for i, c in enumerate(self.hud) if i + 1 != self.bar]
        return colours

    def distance(self, a, b):
        return int((((self.rgb[a] - self.rgb[b]) ** 2) * [2, 4, 3]).sum())

    # ---- squares ----
    def square(self, tx, ty):
        return self.codes[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]

    def fitting_sets(self, tx, ty, extra=()):
        used = set(np.unique(self.square(tx, ty)).tolist()) | set(extra)
        return [k for k in range(4) if used <= set(self.colours_of(k))]

    def refit(self, squares=None):
        """Keep each square's set if it still fits, else take one that does."""
        if squares is None:
            squares = [(tx, ty) for ty in range(H // 8) for tx in range(W // 8)]
        for tx, ty in squares:
            fits = self.fitting_sets(tx, ty)
            if self.cells[ty, tx] not in fits:
                self.cells[ty, tx] = fits[0] if fits else -1

    def bad_squares(self):
        return [(tx, ty) for ty in range(FIRST_ROW, H // 8) for tx in range(W // 8) if self.cells[ty, tx] < 0]

    def tile_count(self):
        """Different squares, the way the converter counts them: by colour position, not colour."""
        seen = set(self.hud_tiles)
        for ty in range(FIRST_ROW, H // 8):
            for tx in range(W // 8):
                k = self.cells[ty, tx]
                block = self.square(tx, ty)
                if k < 0:
                    seen.add(("bad", block.tobytes()))
                    continue
                full = [BLACK] + (self.hud if k == HUD_SET and not self.split else self.sets[k])
                position = {c: i for i, c in reversed(list(enumerate(full)))}
                seen.add(bytes(position[c] for c in block.ravel().tolist()))
        return len(seen)

    # ---- editing ----
    def remember(self):
        self.undo_stack.append((self.codes.copy(), self.cells.copy(), [list(s) for s in self.sets], self.split))
        del self.undo_stack[:-200]
        self.redo_stack.clear()
        self.dirty = True

    def _swap(self, source, target):
        if source:
            target.append((self.codes.copy(), self.cells.copy(), [list(s) for s in self.sets], self.split))
            self.codes, self.cells, self.sets, self.split = source.pop()
            self.dirty = True

    def undo(self):
        self._swap(self.undo_stack, self.redo_stack)

    def redo(self):
        self._swap(self.redo_stack, self.undo_stack)

    def paint(self, x, y, colour, strict=True):
        """One pixel. Strict: only if some set can hold the square afterwards. False if refused."""
        if not (0 <= x < W and FIRST_ROW * 8 <= y < H):
            return False
        tx, ty = x // 8, y // 8
        before = self.codes[y, x]
        self.codes[y, x] = colour
        fits = self.fitting_sets(tx, ty)
        if not fits and strict:
            self.codes[y, x] = before
            return False
        self.refit([(tx, ty)])
        return True

    def use_set(self, tx, ty, k):
        """Give a square set k; colours it lacks become the nearest ones it has."""
        if ty < FIRST_ROW:
            return
        allowed = self.colours_of(k)
        block = self.square(tx, ty)
        for c in np.unique(block).tolist():
            if c not in allowed:
                block[block == c] = min(allowed, key=lambda a: self.distance(a, c))
        self.cells[ty, tx] = k

    def copy(self, x, y, w, h):
        return self.codes[y:y + h, x:x + w].copy()

    def stamp(self, x, y, block):
        h, w = block.shape
        x0, y0 = max(x, 0), max(y, FIRST_ROW * 8)
        x1, y1 = min(x + w, W), min(y + h, H)
        if x1 <= x0 or y1 <= y0:
            return
        self.codes[y0:y1, x0:x1] = block[y0 - y:y1 - y, x0 - x:x1 - x]
        self.refit([(tx, ty) for ty in range(y0 // 8, (y1 + 7) // 8) for tx in range(x0 // 8, (x1 + 7) // 8)])

    def change_set_colour(self, k, position, colour):
        """Change one colour of a set; squares using that set are repainted with the new one."""
        old = self.sets[k][position]
        for ty in range(FIRST_ROW, H // 8):
            for tx in range(W // 8):
                if self.cells[ty, tx] == k:
                    block = self.square(tx, ty)
                    block[block == old] = colour
        self.sets[k][position] = colour
        self.refit()

    def set_split(self, on):
        """Own colours for set 3 below the bars (the game switches them under the health bars)."""
        if on == self.split:
            return
        self.split = on
        if on:
            self.sets[HUD_SET] = list(self.hud)
        self.refit()

    # ---- files ----
    def image(self):
        return Image.fromarray(self.rgb[self.codes].astype(np.uint8))

    def save(self):
        folder = self.root / "art/redraw"
        (folder / "old").mkdir(parents=True, exist_ok=True)
        picture, colours = folder / f"{self.name}.png", folder / f"{self.name}.json"
        stamp = time.strftime("%Y%m%d_%H%M%S")
        for f in (picture, colours):
            if f.exists():
                shutil.copy2(f, folder / "old" / f"{f.stem}_{stamp}{f.suffix}")
        self.image().save(picture)
        colours.write_text(json.dumps({"sets": self.sets, "split": self.split}) + "\n")
        self.source, self.dirty = picture, False
        return picture

    def unimported_export(self):
        """True if the exported picture was painted on elsewhere since the last build."""
        a = self.root / f"art/redraw/export/{self.name}.png"
        b = self.root / f"art/{self.name}_stage_preview.png"
        return a.exists() and b.exists() and Image.open(a).convert("RGB").tobytes() != Image.open(b).convert("RGB").tobytes()


def stage_names(root=ROOT):
    info = Path(root) / "build/stage_colours.json"
    return list(json.loads(info.read_text())["stages"]) if info.exists() else []
