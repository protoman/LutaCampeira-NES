#!/usr/bin/env python3
"""Paint the fighters drawn into the three boss stages out of them, with nearby scenery."""
import numpy as np
from PIL import Image

# the two fighters drawn into each picture, as boxes (left, top, right, bottom)
BOXES = {"president":   [(75, 505, 395, 866), (1375, 492, 1725, 866)],
         "billionaire": [(75, 518, 395, 862), (1395, 496, 1695, 862)],
         "puton":       [(262, 520, 450, 862), (110, 625, 262, 862), (1420, 503, 1715, 862)]}
for name, boxes in BOXES.items():
    a = np.array(Image.open(f"art/backgrounds/{name}.png").convert("RGB")).astype(int)
    out = a.copy()
    taken = np.zeros(a.shape[:2], bool)
    for l, t, r, b in boxes:
        taken[t:b, l:r] = True
    for l, t, r, b in boxes:
        for y0 in range(t, b, 48):                      # each strip finds its own repeat
            y1 = min(y0 + 48, b)
            best = None
            for dx in range(-l + 30, a.shape[1] - r - 30):
                if taken[y0:y1, l + dx:r + dx].any():
                    continue
                # the surroundings must line up: compare what borders the box with what borders the source
                err = sum(np.abs(a[y0:y1, x0:x0 + 28] - a[y0:y1, x0 + dx:x0 + dx + 28]).mean()
                          for x0 in (l - 28, r) if not taken[y0:y1, x0:x0 + 28].any()) + abs(dx) * .004
                if best is None or err < best[0]:
                    best = (err, dx)
            out[y0:y1, l:r] = a[y0:y1, l + best[1]:r + best[1]]
    Image.fromarray(out.astype(np.uint8)).save(f"art/backgrounds/clean/{name}.png")
