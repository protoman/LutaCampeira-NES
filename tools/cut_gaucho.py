#!/usr/bin/env python3
"""art/gaucho_sprites*.png (black background) -> poses 200+ and their anchors (the hat)."""
import json
import numpy as np
from PIL import Image
from scipy import ndimage

SCALE = 42 / 214 * 1.09          # Kwon's ratio, plus 9% because the hat counts in the height
RGB = {1: (0, 0, 0), 2: (128, 16, 0), 3: (252, 216, 168), 4: (248, 248, 248)}
BOXES = {                        # pose: x0, x1, y0, y1 in the sheet
    **{200 + i: (x0, x1, 85, 303) for i, (x0, x1) in enumerate(
        [(25, 145), (146, 259), (260, 379), (381, 496), (498, 603), (604, 732)])},
    **{206 + i: (x0, x1, 85, 303) for i, (x0, x1) in enumerate(
        [(820, 940), (950, 1056), (1060, 1180), (1190, 1294), (1296, 1408), (1410, 1518)])},
    212: (405, 563, 420, 632),   # throw: wind-up
    213: (1190, 1338, 408, 628), # throw: arm out
    221: (216, 360, 725, 980),
    222: (412, 566, 720, 980),
    223: (606, 764, 720, 980),
    224: (796, 970, 720, 980),
}

STAND, JUMP, CROUCH = (65, 300), (395, 636), (765, 985)
BOXES2 = {
    240: (25, 172, *STAND),  241: (188, 380, *STAND), 242: (372, 540, *STAND),   # guard, punch, recover
    244: (990, 1200, *STAND), 245: (1240, 1365, *STAND),                          # high kick, knee
    246: (22, 180, *JUMP),   247: (198, 384, *JUMP),  248: (570, 745, *JUMP),    # air punches
    249: (803, 940, *JUMP),  250: (984, 1195, *JUMP), 251: (1196, 1358, *JUMP),  # jump, air kicks
    252: (20, 170, *CROUCH), 253: (196, 382, *CROUCH), 254: (996, 1172, *CROUCH),
}

def classify(path):
    a = np.array(Image.open(path).convert("RGB")).astype(int)
    r, g = a[..., 0], a[..., 1]
    cls = np.where(a.max(axis=2) > 35, 1, 0)
    cls[(r > 70) & (r > g * 1.5)] = 2
    cls[(r > 170) & (g > 90)] = 3
    cls[(r > 200) & (g > 190) & (a[..., 2] > 130)] = 4
    return cls

FACING_LEFT = range(207, 212)
anchors = {}
jobs = []
for path, boxes in (("art/gaucho_sprites.png", BOXES), ("art/gaucho_sprites_002.png", BOXES2)):
    cls = classify(path)
    jobs += [(n, cls[y0:y1, x0:x1].copy()) for n, (x0, x1, y0, y1) in boxes.items()]
for n, m in jobs:
    lab, count = ndimage.label(ndimage.binary_dilation(m > 0, np.ones((9, 5))))
    sizes = ndimage.sum(m > 0, lab, range(1, count + 1))
    m[lab != 1 + int(np.argmax(sizes))] = 0            # drop neighbours and sparkles
    m[(ndimage.binary_dilation(m > 0, np.ones((7, 7)))) & (m == 0)] = 1     # black outline
    ys, xs = np.nonzero(m)
    m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    hat = np.nonzero(m[:18])[1]
    h, w = round(m.shape[0] * SCALE), round(m.shape[1] * SCALE)
    out = Image.new("RGBA", (w, h))
    for y in range(h):
        for x in range(w):
            cell = m[int(y / SCALE):int((y + 1) / SCALE), int(x / SCALE):int((x + 1) / SCALE)]
            k = np.bincount(cell.ravel(), minlength=5).astype(float)
            if k[1:].sum() < cell.size * .45:
                continue
            k[0] = 0
            k[1] *= .8; k[3] *= 1.2; k[4] *= 1.3
            out.putpixel((x, y), RGB[int(k.argmax())] + (255,))
    ax = float(hat.mean()) * SCALE
    if n in FACING_LEFT:                               # the walk-back row is drawn turned round
        out, ax = out.transpose(Image.FLIP_LEFT_RIGHT), w - 1 - ax
    out.save(f"art/poses/{n}.png")
    anchors[n] = round(ax, 1)

def squash(src, dst, rows):
    """Stand-in poses: take rows out of the legs, lowering the body."""
    p = np.array(Image.open(f"art/poses/{src}.png").convert("RGBA"))
    h = p.shape[0]
    drop = np.linspace(h * .6, h * .9, rows).astype(int)
    Image.fromarray(np.delete(p, drop, axis=0)).save(f"art/poses/{dst}.png")
    anchors[dst] = anchors[src]

squash(240, 230, 1)              # breathing
squash(240, 231, 2)
for pose in (252, 253, 254):     # drawn almost standing height: lower them
    squash(pose, pose, 8)

json.dump(anchors, open("art/poses/gaucho_anchors.json", "w"))
sheet = Image.new("RGB", (8 * 64, -(-len(anchors) // 8) * 64), (176, 176, 176))
for i, n in enumerate(sorted(anchors)):
    im = Image.open(f"art/poses/{n}.png").convert("RGBA")
    sheet.paste(im, (i % 8 * 64 + (64 - im.width) // 2, i // 8 * 64 + 62 - im.height), im)
sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save("art/gaucho_poses_preview.png")
print(len(anchors), "gaucho poses")
