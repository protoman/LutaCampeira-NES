#!/usr/bin/env python3
"""art/sprites/<boss>.png (one numbered sheet) -> NES poses, art/poses/<id>.json and a preview."""
import json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from cut_fighter import RGB, channels, magenta, shrink

# figures of each row, left to right; None = an effect or a spare that the game does not use
ROWS = (
    "idle breathe_b wf1 wf2 wf3 wf4 wb1 wb2 wb3 wb4 crouch jump block cblock",
    "windup punch kick knee kick_high cpunch ckick sweep jpunch jpunch2 jkick jkick2",
    "a1 a2 a3 a4 - - b1 b2 b3 b4 b5 c1 c2 c3 c4",
    "hit chit hit_air down getup win_a win_b",
)

def president(a, fg):     # 1 outline, 2 skin and shirt, 3 navy suit, 4 yellow hair, 6 red tie
    r, g, b = channels(a)
    cls = np.where(fg, 1, 0)
    cls[fg & (b > 55) & (b > r * 1.2)] = 3
    cls[fg & (r > 140) & (g > 70) & (r > b * 1.4) & (g <= r * .76)] = 2
    cls[fg & (np.minimum(np.minimum(r, g), b) > 150)] = 2
    cls[fg & (r > 170) & (g > r * .76) & (b < g * .75)] = 4
    cls[fg & (r > 120) & (g < 70) & (b < 80)] = 6
    return cls

def billionaire(a, fg):   # 1 outline, 2 skin, 3 jacket and trousers, 4 brown hair, 6 pistol
    r, g, b = channels(a)
    cls = np.where(fg, 1, 0)
    cls[fg & (a.max(axis=2) > 42)] = 3
    cls[fg & (r > 55) & (r > b * 1.5) & (r > g * 1.15)] = 4
    cls[fg & (r > 150) & (g > 80) & (r > b * 1.4)] = 2
    cls[fg & (b > 160) & (b > r * 1.25)] = 6
    return cls

def puton(a, fg):         # 1 outline, 2 skin and hair, 3 uniform, 4 gold
    r, g, b = channels(a)
    cls = np.where(fg, 1, 0)
    cls[fg & (a.max(axis=2) > 40)] = 3
    cls[fg & (r > 80) & (r > b * 1.4) & (r > g * 1.1)] = 2
    cls[fg & (r > 150) & (g > 115) & (b < g * .45) & (g > r * .7)] = 4
    cls[fg & (np.minimum(np.minimum(r, g), b) > 150)] = 2
    return cls

#             first pose number, height of the standing figure, colours, classes of the extra layer
WHO = {"president": (900, 43, president, (4, 6)),
       "billionaire": (1000, 42, billionaire, (4, 6)),
       "puton": (1100, 40, puton, (4,))}

def figures(cls):
    """Every figure of the sheet by row; the numbers and loose scraps are too small to count."""
    lab, n = ndimage.label(ndimage.binary_dilation(cls > 0, np.ones((3, 3))))
    rows = [[], [], [], []]
    for i, (ys, xs) in enumerate(ndimage.find_objects(lab), 1):
        m = np.where(lab[ys, xs] == i, cls[ys, xs], 0)
        if (m > 0).sum() < 1500:
            continue
        rows[min(3, (ys.start + ys.stop) // 2 * 4 // cls.shape[0])].append((xs.start, m))
    return [[m for _, m in sorted(row, key=lambda f: f[0])] for row in rows]

def head_at(figure, head):
    """Where the standing figure's head sits best in a pose: the column of its middle."""
    h, w = head.shape
    pad = np.pad(figure, ((h, h), (w, w)))
    score = sum(ndimage.correlate((pad == k).astype(float), (head == k).astype(float), mode="constant")
                for k in (2, 4))
    y, x = np.unravel_index(score.argmax(), score.shape)
    return x - w + (w % 2) / 2, score[y, x] / max(1, np.isin(head, (2, 4)).sum())

def main(name):
    base, height, colours, extra_layer = WHO[name]
    a = np.array(Image.open(f"art/sprites/{name}.png").convert("RGB")).astype(int)
    rows = figures(colours(a, magenta(a)))
    names = [r.split() for r in ROWS]
    got = {}
    for k, (figs, row) in enumerate(zip(rows, names)):
        if len(figs) != len(row) and k == 2:        # the effects may be in pieces or too small
            row = [n for n in row if n != "-"]
        assert len(figs) == len(row), f"{name} row {k + 1}: found {len(figs)} figures, expected {len(row)}"
        got.update({n: m for n, m in zip(row, figs) if n != "-"})
    scale = height / got["idle"].shape[0]
    poses = {}
    for n, m in got.items():
        m = np.pad(m, 1)
        m[ndimage.binary_dilation(m > 0, np.ones((3, 3))) & (m == 0)] = 1     # outline
        s = shrink(m, scale, accent=1.8, head=.3)
        ys, xs = np.nonzero(s)
        poses[n] = s[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    idle = poses["idle"]
    ys, xs = np.nonzero(np.isin(idle[:11], (2, 4)))
    head, mid = idle[:ys.max() + 1, xs.min():xs.max() + 1], (xs.min() + xs.max() + 1) / 2
    ids, anchors = {}, {}
    sheet = Image.new("RGB", (9 * 64, -(-len(poses) // 9) * 60), (90, 140, 190))
    d = ImageDraw.Draw(sheet)
    for i, (n, s) in enumerate(poses.items()):
        num = ids[n] = base + i
        im = Image.new("RGBA", (s.shape[1], s.shape[0]))
        for (y, x), v in np.ndenumerate(s):
            if v:
                im.putpixel((x, y), RGB[int(v)] + (255,))
        im.save(f"art/poses/{num}.png")
        at, match = head_at(s, head)
        anchors[num] = round(float(at if match > .3 else s.shape[1] / 2), 1)
        x, y = i % 9 * 64, i // 9 * 60
        sheet.paste(im, (x + (64 - im.width) // 2, y + 58 - im.height), im)
        d.text((x + 1, y), n, fill=(0, 0, 0))
    json.dump({"ids": ids, "anchors": anchors, "orbs": []}, open(f"art/poses/{name}.json", "w"))
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(f"art/{name}_poses_preview.png")
    print(len(poses), name, "poses")

for name in WHO:
    main(name)
