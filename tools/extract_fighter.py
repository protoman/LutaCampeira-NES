#!/usr/bin/env python3
"""Lift the fighter out of the concept art at NES scale (the mockup pixel is 6x6)."""
from PIL import Image
src = Image.open("art/concept_korean_fighter.png").convert("RGB")
im = src.crop((252, 570, 558, 894)).resize((51, 54), Image.NEAREST)
W, H = im.size

def kind(x, y):
    r, g, b = im.getpixel((x, y))
    if g > 70 and g > r * 1.15 and g > b * 1.3: return 2            # dobok
    if r > 150 and r > g * 1.1 and g > b: return 3                  # skin
    if max(r, g, b) < 65: return 1                                  # outline, hair, belt
    if min(r, g, b) > 190 and y < 9 and 17 < x < 36: return 4       # headband
    return 0

k = {(x, y): kind(x, y) for y in range(H) for x in range(W)}
# keep everything connected to the body; the grey wall and floor drop out
todo = [p for p, v in k.items() if v in (2, 3)]
keep = set(todo)
while todo:
    x, y = todo.pop()
    for q in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
        if k.get(q) and q not in keep:
            keep.add(q); todo.append(q)
# black survives only as outline next to the body, or as hair above the face
face = [p for p in keep if k[p] == 3 and p[1] < 18]
cx = sum(x for x, _ in face) // len(face)
def near(x, y):
    return any(k.get((x+i, y+j)) in (2, 3) for i in (-1, 0, 1) for j in (-1, 0, 1))
keep = {(x, y) for x, y in keep
        if k[x, y] != 1 or near(x, y) or (y < 12 and -9 <= x - cx <= 5)}
RGB = {1: (0, 0, 0), 2: (0, 152, 0), 3: (248, 184, 120), 4: (248, 248, 248)}
out = Image.new("RGBA", im.size)
for p in keep:
    out.putpixel(p, RGB[k[p]] + (255,))
out = out.crop(out.getbbox())
out.save("art/kwon_from_concept.png")

worst = max(sum(any(out.getpixel((i, j))[3] for i in range(x, min(x+8, out.width))
                    for j in range(y, min(y+16, out.height)))
                for x in range(0, out.width, 8)) for y in range(0, out.height, 16))
print("size", out.size, "body sprites per line", worst)
scene = Image.open("art/stage_nes_preview.png").convert("RGBA").resize((256, 240), Image.NEAREST)
scene.alpha_composite(out, (45, 208 - out.height))
scene.alpha_composite(out.transpose(Image.FLIP_LEFT_RIGHT), (165, 208 - out.height))
scene.resize((768, 720), Image.NEAREST).save("art/kwon_from_concept_preview.png")
