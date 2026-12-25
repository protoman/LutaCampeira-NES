#!/usr/bin/env python3
"""Kwon Tae-ho sprite drafts, redrawn from art/concept_korean_fighter.png.
Values: 0 clear, 1 black, 2 dobok, 3 skin (body layer); 4 white (overlay layer)."""
from PIL import Image, ImageDraw

HEAD = [            # 16 x 17, facing right
    "....11111111....",
    "..111111111111..",
    ".11111111111111.",
    ".11111111111111.",
    ".44444444444444.",
    ".44444444444444.",
    "11111133333333..",
    "11111333113113..",
    ".1113333313313..",
    ".11133333333331.",
    ".1133133333333..",
    "..13333333333...",
    "..1333333111....",
    "...13333333.....",
    "....133333......",
    ".....3333.......",
]

def limb(d, pts, colour, width):
    """Thick jointed limb with a 1px black outline."""
    for w, c in ((width + 2, 1), (width, colour)):
        d.line(pts, fill=c, width=w, joint="curve")
        for x, y in (pts[0], pts[-1]):
            r = (w - 1) / 2
            d.ellipse([x - r, y - r, x + r, y + r], fill=c)

def shape(d, pts, colour):
    d.polygon(pts, fill=colour, outline=1)

def head(im, x, y):
    for j, row in enumerate(HEAD):
        for i, ch in enumerate(row):
            if ch != ".":
                im.putpixel((x + i, y + j), int(ch))

def idle():
    im = Image.new("P", (32, 64), 0)
    d = ImageDraw.Draw(im)
    limb(d, [(21, 29), (24, 34), (25, 29)], 2, 3)          # far arm
    limb(d, [(13, 46), (7, 52), (5, 59)], 2, 5)            # back leg
    limb(d, [(19, 46), (24, 51), (25, 59)], 2, 5)          # front leg
    shape(d, [(2, 59), (7, 59), (9, 63), (1, 63)], 3)      # feet
    shape(d, [(23, 59), (27, 59), (31, 63), (23, 63)], 3)
    shape(d, [(9, 24), (22, 24), (22, 43), (23, 47), (9, 47), (10, 40)], 2)
    d.polygon([(14, 24), (19, 24), (17, 30)], fill=3)      # open collar
    d.line([(13, 25), (17, 31), (20, 25)], fill=1)
    d.rectangle([9, 41, 22, 43], fill=1)                   # black belt
    d.line([(16, 43), (14, 49)], fill=1, width=2)
    d.line([(17, 43), (19, 49)], fill=1, width=2)
    head(im, 8, 8)
    shape(d, [(25, 24), (29, 24), (30, 29), (26, 30)], 3)  # far fist
    limb(d, [(10, 28), (8, 36), (15, 33)], 2, 4)           # near arm
    shape(d, [(15, 30), (20, 30), (20, 35), (15, 35)], 3)  # near fist
    return im

def kick():
    im = Image.new("P", (48, 64), 0)
    d = ImageDraw.Draw(im)
    limb(d, [(13, 45), (14, 52), (12, 60)], 2, 5)          # standing leg
    shape(d, [(9, 59), (14, 59), (18, 63), (9, 63)], 3)
    limb(d, [(15, 43), (27, 40), (40, 36)], 2, 6)          # kicking leg
    shape(d, [(40, 30), (44, 31), (46, 40), (41, 41)], 3)  # heel forward
    shape(d, [(3, 26), (15, 23), (20, 39), (21, 46), (10, 48), (8, 40)], 2)
    d.polygon([(9, 24), (14, 23), (13, 29)], fill=3)
    d.line([(8, 25), (13, 30), (15, 24)], fill=1)
    d.line([(9, 42), (20, 39)], fill=1, width=3)
    d.line([(12, 43), (8, 49)], fill=1, width=2)
    head(im, 0, 8)
    limb(d, [(12, 29), (20, 34), (25, 28)], 2, 3)
    shape(d, [(24, 23), (28, 23), (29, 28), (25, 29)], 3)
    return im

POSES = {"idle": idle(), "kick": kick()}

def sprites_per_line(im):
    """Worst sprites per scanline for one fighter: body cells plus white overlay cells."""
    worst = 0
    for y in range(0, 64, 16):
        n = 0
        for layer in ((1, 2, 3), (4,)):
            for x in range(0, im.width, 8):
                n += any(v in layer for v in im.crop((x, y, x + 8, y + 16)).getdata())
        worst = max(worst, n)
    return worst

def colour(im, dobok):
    rgb = {1: (0, 0, 0), 2: dobok, 3: (248, 192, 168), 4: (248, 248, 248)}
    out = Image.new("RGBA", im.size)
    out.putdata([rgb[v] + (255,) if v else (0, 0, 0, 0) for v in im.getdata()])
    return out

if __name__ == "__main__":
    scene = Image.open("art/stage_nes_preview.png").convert("RGBA").resize((256, 240), Image.NEAREST)
    green, blue = (0, 152, 0), (48, 104, 248)
    for pose, x, dobok, flip in (("idle", 30, green, False), ("kick", 100, green, False),
                                 ("idle", 190, blue, True)):
        s = colour(POSES[pose], dobok)
        if flip:
            s = s.transpose(Image.FLIP_LEFT_RIGHT)
        scene.alpha_composite(s, (x, 208 - 64))
    scene.resize((768, 720), Image.NEAREST).save("art/kwon_preview.png")
    for name, im in POSES.items():
        print(name, "sprites per line:", sprites_per_line(im))
