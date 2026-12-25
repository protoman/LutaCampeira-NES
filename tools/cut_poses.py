#!/usr/bin/env python3
"""Cut every pose out of art/poses_00*.png and shrink it to NES size.
The first pose (standing idle) becomes IDLE_HEIGHT; the others use the same ratio."""
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
from scipy import ndimage

IDLE_HEIGHT = 42
RGB = {1: (0, 0, 0), 2: (0, 152, 0), 3: (248, 184, 120), 4: (248, 248, 248)}

def classify(a):
    r, g, b = (a[..., i].astype(int) for i in range(3))
    k = np.zeros(r.shape, np.uint8)
    k[(g > 60) & (g > r * 1.3) & (g > b * 1.5)] = 2
    k[(r > 150) & (g > 80) & (r > g * 1.15) & (g > b * 1.2)] = 3
    k[np.maximum(np.maximum(r, g), b) < 55] = 1
    k[np.minimum(np.minimum(r, g), b) > 190] = 4
    k[a[..., 3] < 200] = 0
    return k

poses = []                       # (sheet, row, x, class array)
for sheet in (1, 2):
    k = classify(np.array(Image.open(f"art/poses_00{sheet}.png").convert("RGBA")))
    lab, _ = ndimage.label(k > 0, structure=np.ones((3, 3)))
    for i, (ys, xs) in enumerate(ndimage.find_objects(lab), 1):
        m = np.where(lab[ys, xs] == i, k[ys, xs], 0)
        h = m.shape[0]
        if h < 100 or (m == 2).sum() < 1500:   # labels, effects, fireballs
            continue
        low = m[int(h * .3):]
        low[low == 4] = 0                      # white only belongs to the headband
        poses.append((sheet, (ys.start + ys.stop) // 2 // 320, xs.start, m))
poses.sort(key=lambda p: p[:3])

scale = IDLE_HEIGHT / poses[0][3].shape[0]

def shrink(m, scale=scale):
    h, w = round(m.shape[0] * scale), round(m.shape[1] * scale)
    out = np.zeros((h, w), np.uint8)
    for y in range(h):
        for x in range(w):
            cell = m[int(y / scale):int((y + 1) / scale), int(x / scale):int((x + 1) / scale)]
            n = np.bincount(cell.ravel(), minlength=5).astype(float)
            if n[1:].sum() < cell.size * .45:
                continue
            n[0] = 0
            n[1] *= 1.3; n[4] *= 2.0           # keep outline and headband
            out[y, x] = n.argmax()
    return out

def image(s):
    im = Image.new("RGBA", (s.shape[1], s.shape[0]))
    for (y, x), v in np.ndenumerate(s):
        if v:
            im.putpixel((x, y), RGB[int(v)] + (255,))
    return im

Path("art/poses").mkdir(exist_ok=True)
COLS, CW, CH = 8, 64, 64
sheet_im = Image.new("RGBA", (COLS * CW, -(-len(poses) // COLS) * CH), (176, 176, 176, 255))
d = ImageDraw.Draw(sheet_im)
widths = []
for n, p in enumerate(poses):
    im = image(shrink(p[3]))
    im.save(f"art/poses/{n:02d}.png")
    x, y = n % COLS * CW, n // COLS * CH
    sheet_im.alpha_composite(im, (x + (CW - im.width) // 2, y + CH - 2 - im.height))
    d.text((x + 2, y + 1), str(n), fill=(0, 0, 0))
    widths.append(im.width)
sheet_im.resize((sheet_im.width * 3, sheet_im.height * 3), Image.NEAREST).save("art/poses_42px.png")
print(len(poses), "poses")
for limit in (32, 40, 48, 99):
    lo = {32: 0, 40: 32, 48: 40, 99: 48}[limit]
    print(f"{-(-limit // 8) if limit < 99 else '7+'} sprites across:", [n for n, w in enumerate(widths) if lo < w <= limit])

def breathe(depth):
    """Poses 50 and 51: idle settling lower, knees out; at depth 2 the front fist dips."""
    a = np.array(Image.open("art/poses/00.png").convert("RGBA"))
    w = a.shape[1]
    legs = a[29:36].copy()                      # knees and shins
    a[29:36] = 0
    a[29:36, :13] = legs[:, 1:14]               # back leg 1 px left
    a[29:36, 15:] = legs[:, 14:w - 1]           # front leg 1 px right
    if depth == 2:
        fist = a[9:19, 22:].copy()
        a[9:19, 22:] = 0
        a[10:20, 22:][fist[..., 3] > 0] = fist[fist[..., 3] > 0]
    drop = [34] if depth == 1 else [31, 34]     # shorter legs lower the whole body
    Image.fromarray(np.delete(a, drop, axis=0)).save(f"art/poses/{49 + depth}.png")

breathe(1)
breathe(2)

def extra_sheet(sheet, first, row_height, enlarge=1.0):
    """Later sheets get their own numbers, so earlier poses keep theirs."""
    k = classify(np.array(Image.open(f"art/poses_{sheet:03d}.png").convert("RGBA")))
    lab, _ = ndimage.label(k > 0, structure=np.ones((3, 3)))
    found = []
    for i, (ys, xs) in enumerate(ndimage.find_objects(lab), 1):
        m = np.where(lab[ys, xs] == i, k[ys, xs], 0)
        if m.shape[0] < 100 or (m == 2).sum() < 1500:
            continue
        low = m[int(m.shape[0] * .3):]
        low[low == 4] = 0
        found.append(((ys.start + ys.stop) // 2 // row_height, xs.start, m))
    found.sort(key=lambda p: p[:2])
    for n, p in enumerate(found, first):
        image(shrink(p[2], scale * enlarge)).save(f"art/poses/{n}.png")
    print(f"sheet {sheet}:", [sum(p[0] == r for p in found) for r in range(4)], "poses per row")

extra_sheet(3, 60, 256, enlarge=1.15)   # drawn smaller than sheet 1
