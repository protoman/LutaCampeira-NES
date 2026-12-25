#!/usr/bin/env python3
"""Shrink art/kwon_from_concept.png, keeping its proportions and palette."""
from PIL import Image
src = Image.open("art/kwon_from_concept.png").convert("RGBA")

def shrink(height):
    width = round(src.width * height / src.height)
    big = src.resize((width * 8, height * 8), Image.NEAREST)
    out = Image.new("RGBA", (width, height))
    for y in range(height):
        for x in range(width):
            px = list(big.crop((x*8, y*8, x*8+8, y*8+8)).getdata())
            solid = [p for p in px if p[3]]
            if len(solid) < 28:
                continue
            # thin features (outline, headband) would lose a plain majority vote
            weight = lambda c: solid.count(c) * (1.6 if c[:3] in ((0, 0, 0), (248, 248, 248)) else 1)
            out.putpixel((x, y), max(set(solid), key=weight))
    return out

scene = Image.open("art/stage_nes_preview.png").convert("RGBA").resize((256, 240), Image.NEAREST)
for height, x in ((54, 8), (48, 100), (42, 180)):
    s = src if height == src.height else shrink(height)
    s.save(f"art/kwon_{height}px.png")
    scene.alpha_composite(s, (x, 208 - height))
    print(height, "px tall:", s.width, "wide,", -(-s.width // 8), "sprites across")
scene.resize((768, 720), Image.NEAREST).save("art/kwon_sizes_preview.png")
