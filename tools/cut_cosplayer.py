#!/usr/bin/env python3
"""art/sprites/cosplayer*.png -> poses 300+, their anchors (the bow) and the projectile."""
import json
import numpy as np
from PIL import Image
from scipy import ndimage

IDLE_HEIGHT = 41
# dark, skin, shirt, bow
RGB = {1: (0, 0, 0), 2: (252, 168, 100), 3: (240, 240, 240), 4: (216, 40, 0)}

def classify(path, magenta):
    a = np.array(Image.open(path).convert("RGB")).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    if magenta:
        fg = ~((r > 170) & (b > 170) & (g < 110))
    else:       # the hair is nearly as black as the sheet: close and fill it back in
        lit = a.max(axis=2) > 22
        fg = ndimage.binary_fill_holes(ndimage.binary_closing(lit, np.ones((3, 3)), iterations=3)) | lit
    cls = np.where(fg, 1, 0)
    cls[fg & (r > 150) & (g > 80) & (r > b * 1.25) & (r > g * 1.1)] = 2
    cls[fg & (np.minimum(np.minimum(r, g), b) > 150)] = 3
    cls[fg & (r > 120) & (g < 75) & (b < 100)] = 4
    return cls

STAND, ATTACK, SPECIAL = (44, 252), (302, 496), (598, 756)
SHEET1 = {   # pose: x0, x1, y0, y1
    300: (22, 146, *STAND),                                    # idle
    301: (172, 264, *STAND), 302: (264, 346, *STAND),          # walk forward
    303: (397, 478, *STAND), 304: (470, 560, *STAND),
    305: (594, 686, *STAND), 306: (686, 766, *STAND),          # walk back
    307: (766, 850, *STAND), 308: (854, 930, *STAND),
    309: (960, 1064, *STAND), 310: (1104, 1212, *STAND),       # crouch, jump
    311: (1256, 1354, *STAND), 312: (1396, 1488, *STAND),      # block, low block
    313: (141, 281, *ATTACK),                                  # punch
    314: (320, 405, *ATTACK), 315: (433, 517, *ATTACK),        # knee, knee higher
    316: (546, 661, *ATTACK), 317: (681, 800, *ATTACK),        # high kick, low punch
    318: (826, 958, *ATTACK),                                  # sweep
    319: (1074, 1180, *ATTACK), 320: (1186, 1281, *ATTACK),    # air punches
    321: (1301, 1435, *ATTACK),                                # air kick
    322: (20, 118, *SPECIAL), 323: (138, 255, *SPECIAL),       # throw
    324: (684, 763, *SPECIAL),                                 # rise: coil
    325: (780, 858, *SPECIAL), 326: (884, 962, *SPECIAL),
    327: (1105, 1201, *SPECIAL), 328: (1206, 1295, *SPECIAL),  # dash
    329: (1297, 1420, *SPECIAL),
}
SHEET2 = {   # short kick, low kick, air knee, uppercut
    330: (8, 372, 180, 800), 331: (438, 775, 180, 800),
    332: (814, 1102, 180, 800), 333: (1208, 1470, 180, 800),
}

def biggest(m):
    """The figure in a box, without bits of its neighbours."""
    lab, n = ndimage.label(ndimage.binary_dilation(m > 0, np.ones((5, 3))))
    sizes = ndimage.sum(m > 0, lab, range(1, n + 1))
    m = np.where(lab == 1 + int(np.argmax(sizes)), m, 0)
    ys, xs = np.nonzero(m)
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

def figures(path, magenta, boxes):
    cls = classify(path, magenta)
    return {n: biggest(cls[y0:y1, x0:x1].copy()) for n, (x0, x1, y0, y1) in boxes.items()}

one = figures("art/sprites/cosplayer.png", False, SHEET1)
two = figures("art/sprites/cosplayer_002.png", True, SHEET2)
scale = IDLE_HEIGHT / one[300].shape[0]
# the second sheet is drawn bigger: a standing kick is as tall as the same kick on the first
ratio = two[330].shape[0] / np.median([one[k].shape[0] for k in (314, 315, 316)])
print(f"second sheet is {ratio:.2f} times bigger")

def shrink(m, s):
    h, w = round(m.shape[0] * s), round(m.shape[1] * s)
    out = np.zeros((h, w), np.uint8)
    for y in range(h):
        for x in range(w):
            cell = m[int(y / s):int((y + 1) / s), int(x / s):int((x + 1) / s)]
            k = np.bincount(cell.ravel(), minlength=5).astype(float)
            if k[1:].sum() < cell.size * .45:
                continue
            k[0] = 0
            k[2] *= 1.2; k[3] *= 1.2; k[4] *= 1.3
            out[y, x] = k.argmax()
    return out

def bow_only(s):
    """Only the hair bow gets its own sprite layer: other red goes dark."""
    lab, n = ndimage.label(s == 4, structure=np.ones((3, 3)))
    if not n:
        return s
    tops = [np.nonzero(lab == i)[0].min() for i in range(1, n + 1)]
    for i, top in enumerate(tops, 1):
        if top > min(tops) + 4:
            s[lab == i] = 1
    return s

def save(n, s):
    im = Image.new("RGBA", (s.shape[1], s.shape[0]))
    for (y, x), v in np.ndenumerate(s):
        if v:
            im.putpixel((x, y), RGB[int(v)] + (255,))
    im.save(f"art/poses/{n}.png")
    xs = np.nonzero(s == 4)[1]
    anchors[n] = round(float(xs.mean()), 1)

anchors, cut = {}, {}
for figs, s in ((one, scale), (two, scale / ratio)):
    for n, m in figs.items():
        m = m.copy()
        m[ndimage.binary_dilation(m > 0, np.ones((3, 3))) & (m == 0)] = 1       # outline
        cut[n] = bow_only(shrink(np.pad(m, 1), s))
        save(n, cut[n])
for dst, rows in ((340, 1), (341, 2)):                  # breathing: shorten the legs
    h = cut[300].shape[0]
    save(dst, np.delete(cut[300], np.linspace(h * .65, h * .9, rows).astype(int), axis=0))

react = figures("art/sprites/cosplayer.png", False, {       # knocked down, victory
    390: (373, 534, 815, 1000), 391: (545, 766, 815, 1000), 392: (795, 940, 815, 1000),
    393: (1224, 1344, 815, 1000), 394: (1371, 1486, 815, 1000)})
for n, m in react.items():
    m = m.copy()
    m[ndimage.binary_dilation(m > 0, np.ones((3, 3))) & (m == 0)] = 1
    save(n, bow_only(shrink(np.pad(m, 1), scale)))

# projectile: two 16x16 frames in the colours 1 mid, 2 light, 3 edge
a = np.array(Image.open("art/sprites/cosplayer.png").convert("RGB")).astype(int)
orbs = []
for x0, x1 in ((505, 568), (578, 645)):
    box = a[640:696, x0:x1]
    r, g, b = box[..., 0], box[..., 1], box[..., 2]
    k = np.where(r > 150, 3, 0)
    k[(r > 200) & (g > 120)] = 1
    k[(r > 220) & (g > 180)] = 2
    ys, xs = np.nonzero(k)
    im = Image.fromarray(k[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.uint8))
    w, h = 16, max(8, round(16 * im.height / im.width))
    orb = Image.new("L", (16, 16), 0)
    orb.paste(im.resize((w, h), Image.NEAREST), (0, (16 - h) // 2))
    orbs.append(np.array(orb).tolist())

json.dump({"anchors": anchors, "orbs": orbs}, open("art/poses/cosplayer.json", "w"))
sheet = Image.new("RGB", (9 * 64, -(-len(anchors) // 9) * 56), (90, 140, 90))
from PIL import ImageDraw
d = ImageDraw.Draw(sheet)
for i, n in enumerate(sorted(anchors)):
    im = Image.open(f"art/poses/{n}.png").convert("RGBA")
    x, y = i % 9 * 64, i // 9 * 56
    sheet.paste(im, (x + (64 - im.width) // 2, y + 54 - im.height), im)
    d.text((x + 1, y), str(n), fill=(0, 0, 0))
sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save("art/cosplayer_poses_preview.png")
print(len(anchors), "cosplayer poses")
