#!/usr/bin/env python3
"""art/sprites/extra_*.png -> breathing, knockdown and victory poses of the first three fighters."""
import numpy as np
from PIL import Image
from scipy import ndimage

def channels(a):
    return a[..., 0], a[..., 1], a[..., 2]

def magenta(a):
    r, g, b = channels(a)
    return (r > 170) & (b > 170) & (g < 110)

def taekwon(a):      # 1 black, 2 green, 3 skin, 4 white headband
    r, g, b = channels(a)
    k = np.ones(r.shape, np.uint8)
    k[(g > 60) & (g > r * 1.3) & (g > b * 1.5)] = 2
    k[(r > 150) & (g > 80) & (r > g * 1.15) & (g > b * 1.2)] = 3
    k[np.minimum(np.minimum(r, g), b) > 190] = 4
    return k

def rodrigo(a):      # the classes of cut_gaucho.py
    r, g, b = channels(a)
    k = np.ones(r.shape, np.uint8)
    k[(r > 70) & (r > g * 1.5)] = 2
    k[(r > 205) & (g > 125)] = 3       # higher than cut_gaucho: lit trousers stay dark
    k[(r > 200) & (g > 190) & (b > 130)] = 4
    return k

def cosplayer(a):    # 1 dark, 2 skin, 3 white, 4 red bow
    r, g, b = channels(a)
    k = np.ones(r.shape, np.uint8)
    k[(r > 150) & (g > 80) & (r > b * 1.25) & (r > g * 1.1)] = 2
    k[np.minimum(np.minimum(r, g), b) > 150] = 3
    k[(r > 120) & (g < 75) & (b < 100)] = 4
    return k

def figures(name, count, classify):
    """The figures from left to right; the numbers under them are too low to count."""
    a = np.array(Image.open(f"art/sprites/extra_{name}.png").convert("RGB")).astype(int)
    fg = ~magenta(a)
    cls = np.where(fg, classify(a), 0)
    lab, _ = ndimage.label(ndimage.binary_dilation(fg, np.ones((5, 5))))
    found = []
    for i, (ys, xs) in enumerate(ndimage.find_objects(lab), 1):
        m = np.where(lab[ys, xs] == i, cls[ys, xs], 0)
        y, x = np.nonzero(m)
        found.append((int((m > 0).sum()), xs.start, m[y.min():y.max() + 1, x.min():x.max() + 1]))
    found = sorted(found, key=lambda f: -f[0])[:count]       # the numbers are the small ones
    assert len(found) == count, (name, len(found))
    return [m for _, _, m in sorted(found, key=lambda f: f[1])]

def shrink(m, s, weight):
    m = np.pad(m, 2)
    m[ndimage.binary_dilation(m > 0, np.ones((3, 3))) & (m == 0)] = 1     # outline
    h, w = round(m.shape[0] * s), round(m.shape[1] * s)
    out = np.zeros((h, w), np.uint8)
    for y in range(h):
        for x in range(w):
            cell = m[int(y / s):int((y + 1) / s), int(x / s):int((x + 1) / s)]
            k = np.bincount(cell.ravel(), minlength=5).astype(float)
            if k[1:].sum() < cell.size * .45:
                continue
            k[0] = 0
            out[y, x] = (k * weight).argmax()
    ys, xs = np.nonzero(out)
    return out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

def save(n, s, rgb):
    im = Image.new("RGBA", (s.shape[1], s.shape[0]))
    for (y, x), v in np.ndenumerate(s):
        if v:
            im.putpixel((x, y), rgb[int(v)] + (255,))
    im.save(f"art/poses/{n}.png")

def fighter(name, classify, idle, base, rgb, weight):
    figs = figures(name, 7, classify)
    height = Image.open(f"art/poses/{idle}.png").height
    scale = height / figs[0].shape[0]           # pose 1 is the idle stance, for size
    # breathing out, knocked into the air, lying, getting up, two victory poses
    for n, m in zip((base + 3, base, base + 1, base + 2, base + 4, base + 5), figs[1:]):
        save(n, shrink(m, scale, weight), rgb)

fighter("taekwon", taekwon, "00", 190,
        {1: (0, 0, 0), 2: (0, 152, 0), 3: (248, 184, 120), 4: (248, 248, 248)},
        np.array([1, 1.3, 1, 1, 2.0]))
fighter("rodrigo", rodrigo, "240", 290,
        {1: (0, 0, 0), 2: (128, 16, 0), 3: (252, 216, 168), 4: (248, 248, 248)},
        np.array([1, .8, 1, 1.2, 1.3]))

idle, out_breath = figures("cosplayer", 2, cosplayer)
s = shrink(out_breath, Image.open("art/poses/300.png").height / idle.shape[0], np.array([1, 1, 1.2, 1.2, 1.3]))
lab, n = ndimage.label(s == 4, structure=np.ones((3, 3)))      # only the bow stays red
tops = [np.nonzero(lab == i)[0].min() for i in range(1, n + 1)]
for i, top in enumerate(tops, 1):
    if top > min(tops) + 4:
        s[lab == i] = 1
save(345, s, {1: (0, 0, 0), 2: (252, 168, 100), 3: (240, 240, 240), 4: (216, 40, 0)})
