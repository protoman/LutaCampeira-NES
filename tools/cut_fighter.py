#!/usr/bin/env python3
"""Cut a fighter's sprite sheets into NES poses. Usage: cut_fighter.py capoeira|indigena
Writes art/poses/<base+n>.png, art/poses/<id>.json (anchors, projectile) and a preview."""
import json, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

# class -> colour in the pose files: 1 dark, 2 skin, 3 clothes, 4 headgear (own sprite layer)
RGB = {6: (188, 188, 188), 1: (0, 0, 0), 2: (252, 168, 100), 3: (240, 240, 240), 4: (216, 40, 0), 5: (0, 168, 0)}

def channels(a):
    return a[..., 0], a[..., 1], a[..., 2]

def magenta(a):
    r, g, b = channels(a)
    return ~((r > 170) & (b > 170) & (g < 110))

def flat(a):                       # an even dark backdrop: its colour is the corner's
    return np.abs(a - a[3, 3]).max(axis=2) > 18

def glow(a):
    """A brown backdrop with a soft glow: keep bright pixels, the black around them, and holes."""
    hi, lo = a.max(axis=2), a.min(axis=2)
    bright = (hi > 150) | ((a[..., 1] > 75) & (a[..., 1] > a[..., 0] * 1.15))
    black = hi < 30
    near = ndimage.binary_dilation(bright, np.ones((3, 3)), iterations=14)
    m = bright | (black & near)
    return ndimage.binary_fill_holes(ndimage.binary_closing(m, np.ones((3, 3))))

def capoeira_colours(a, fg):
    """1 outline and hair, 2 skin, 5 green (trousers, sash, headband; white in the art)."""
    r, g, b = channels(a)
    cls = np.where(fg, 1, 0)
    cls[fg & (r > 90) & (r > g * 1.25) & (g >= b)] = 2
    white = fg & (np.minimum(np.minimum(r, g), b) > 130)
    lab, n = ndimage.label(white)
    size = ndimage.sum(white, lab, range(n + 1))
    cls[white] = 5
    cls[white & (size[lab] < 90)] = 2          # eyes and teeth are not trousers
    cls[fg & (g > 80) & (g > r * .95) & (g > b * 1.4)] = 5
    return cls

def disk(r):
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r

def add_shirt(m, h0):
    """Paint a white sleeveless shirt (3) on the chest; h0 = height of the standing figure."""
    skin, green = m == 2, m == 5
    hair, n = ndimage.label(ndimage.binary_opening(m == 1, disk(max(2, round(h0 * .035)))))
    lab, count = ndimage.label(green)
    if not n or not count:
        return m
    big = 1 + int(np.argmax(ndimage.sum(hair > 0, hair, range(1, n + 1))))
    head = np.array(ndimage.center_of_mass(hair == big))
    # trousers: the largest green area. The waist is its part nearest the head.
    big = 1 + int(np.argmax(ndimage.sum(green, lab, range(1, count + 1))))
    pts = np.argwhere(lab == big)
    d = np.hypot(*(pts - head).T)
    waist = pts[d <= np.percentile(d, 8)].mean(axis=0)
    chin = head + (waist - head) / np.linalg.norm(waist - head) * h0 * .17
    yy, xx = np.mgrid[:m.shape[0], :m.shape[1]]
    along = waist - chin
    t = np.clip(((yy - chin[0]) * along[0] + (xx - chin[1]) * along[1]) / (along @ along), 0, 1)
    torso = np.hypot(yy - chin[0] - t * along[0], xx - chin[1] - t * along[1]) < h0 * .095
    # neckline: nothing nearer the head than this, measured towards the waist, is shirt
    down = (waist - head) / np.linalg.norm(waist - head)
    below = (yy - head[0]) * down[0] + (xx - head[1]) * down[1] > h0 * .23
    m[skin & torso & below] = 3
    return m

def indigena_colours(a, fg):
    r, g, b = channels(a)
    cls = np.where(fg, 1, 0)
    cls[fg & (r > 130) & (g > 60) & (r > b * 1.5)] = 2
    cls[fg & (r > 170) & (g > 140) & (b > 60) & (g > r * .72)] = 3  # skirt and top
    cls[fg & (r > 120) & (g < 60) & (b < 70)] = 4                   # feathers: red,
    cls[fg & (r > 200) & (g > 180) & (b < 70)] = 4                  # yellow
    cls[fg & (g > 70) & (g > r * 1.15) & (g > b)] = 4               # and green
    return cls

def trucker_colours(a, fg):
    """1 outline, hair, boots and tyre, 2 skin, 3 denim, 4 red (cap, jack), 6 white."""
    r, g, b = channels(a)
    cls = np.where(fg, 1, 0)
    cls[fg & (r > 140) & (g > 70) & (r > b * 1.4) & (g > r * .45)] = 2
    cls[fg & (b > 90) & (b > r * 1.3)] = 3
    cls[fg & (r > 110) & (g < r * .4) & (b < r * .55)] = 4
    cls[fg & (np.minimum(np.minimum(r, g), b) > 150)] = 6
    return cls

def spy_colours(a, fg):
    """1 outline and hair, 2 skin, 3 pink, 6 white (only the fan has much of it)."""
    r, g, b = channels(a)
    cls = np.where(fg, 1, 0)
    cls[fg & (r > 150) & (g > 90) & (r > b * 1.25)] = 2
    cls[fg & (r > 120) & (g < 100) & (b > 60)] = 3
    cls[fg & (r > 120) & (g < 60)] = 3
    cls[fg & (np.minimum(np.minimum(r, g), b) > 170)] = 6
    return cls

def pick(*rows):
    """name: (x0, x1, y0, y1) from rows of (y0, y1, "name x0 x1, ...")."""
    return {n: (int(a), int(b), y0, y1) for y0, y1, text in rows
            for n, a, b in (item.split() for item in text.split(","))}

def fighter_colours(a, fg):
    """1 outline, hair, jacket, boots; 2 skin, 3 shirt and jeans, 4 orange cap."""
    r, g, b = channels(a)
    cls = np.where(fg, 1, 0)
    cls[fg & (b > 62) & (b > r * 1.12)] = 3
    cls[fg & (r > 150) & (g > 100) & (b > 60) & (r > g * 1.1)] = 2
    cls[fg & (r > 150) & (g > 55) & (g < 165) & (b < 75) & (r > g * 1.4)] = 4
    return cls

WHO = {
 "fighter": dict(
  base=800, height=42, colours=fighter_colours, stray=None, head=.3,
  sheets=[("art/sprites/fighter.png", magenta, pick(
     (40, 224, "idle 14 108, breathe_b 124 222, wf1 242 325, wf2 350 432, wf3 440 525, wf4 552 632, "
               "wb1 646 732, wb2 760 840, wb3 855 925, wb4 940 1022, crouch 1040 1122, jump 1138 1248, "
               "block 1284 1380, cblock 1424 1515"),
     (296, 472, "windup 14 108, punch 126 242, kick 264 366, knee 388 462, kick_high 482 610, "
                "cpunch 630 742, ckick 746 868, sweep 876 1002, jpunch 996 1084, jpunch2 1205 1297, "
                "jkick 1311 1408, jkick2 1417 1526"),
     (536, 726, "cast_a 10 118, cast_b 124 222, cast 226 327, coil 618 697, rise 730 808, "
                "uppercut 902 960, fall 988 1052, dash_hit 1160 1276, dash_a 1070 1152, dash_b 1262 1345"))),
  ],
  orbs=[(462,502,612,652), (550,592,612,652)]),
 "trucker": dict(
  base=600, height=42, colours=trucker_colours, stray=None, head=.3,
  sheets=[("art/sprites/trucker.png", magenta, pick(
     (88, 240, "idle 35 128, wf1 165 250, wf2 262 348, wf3 362 445, wf4 468 535, wb1 595 672, "
               "wb2 685 758, wb3 772 848, wb4 855 932, crouch 982 1080, jump 1140 1235, "
               "block 1285 1372, cblock 1415 1505"),
     (338, 472, "windup 20 108, punch 118 220, knee 405 482, kick 255 362, kick_high 498 615, "
                "cpunch 640 755, ckick 780 900, sweep 922 1048, jpunch 1072 1160, jpunch2 1165 1255, "
                "jkick2 1390 1526"),
     (570, 740, "cast_a 40 165, roll_a 178 300, dash_end 410 505, coil 558 655, jack_up 672 765, "
                "jack_down 785 860, fall 895 975, horn_a 1045 1155, horn_b 1175 1265, horn 1295 1415, "
                "horn_end 1425 1515"))),
   ("art/sprites/trucker_002.png", magenta, pick(
     (320, 645, "idle 25 182, idle2 250 405, dash_a 470 718, dash_b 765 1020, rise 1085 1240, "
                "jkick 1295 1520")))],
  orbs=[]),
 "spy": dict(
  base=700, height=41, colours=spy_colours, stray=None, head=.3,
  sheets=[("art/sprites/spy.png", magenta, pick(
     (90, 262, "idle 20 130, wf1 305 395, wf2 398 482, wf3 485 565, wf4 565 650, wb1 668 750, "
               "wb2 750 830, wb3 832 910, wb4 908 990, crouch 1008 1090, jump 1138 1228, "
               "block 1280 1375, cblock 1415 1502"),
     (355, 512, "windup 18 112, punch 128 235, kick 258 352, knee 405 462, kick_high 480 608, "
                "cpunch 625 725, ckick 755 865, sweep 888 1000, jpunch 1022 1100, jpunch2 1110 1200"),
     (598, 756, "cast_a 1052 1155, cast_b 1170 1275, cast 1292 1412, coil 570 662, "
                "leap 790 875, rise 900 985, flurry_a 22 122, flurry_c 405 495"))),
   ("art/sprites/spy_002.png", magenta, pick(
     (385, 645, "idle 20 148, idle2 188 318, jkick 368 540, jkick2 552 785, flurry_b 835 1022, "
                "flurry_d 1055 1220")))],
  orbs=[(1270,1368,478,550), (1435,1515,470,545)]),
 "capoeira": dict(
  base=400, height=39, colours=capoeira_colours, stray=3, head=.34,
  sheets=[("art/sprites/capoeira.png", flat, {
     "idle": (12,135,36,198), "wf1": (145,252,36,198), "wf2": (252,345,36,198), "wf3": (343,448,36,198),
     "wf4": (450,558,36,198), "wb1": (570,676,36,198), "wb2": (676,766,36,198), "wb3": (766,866,36,198),
     "wb4": (866,962,36,198), "crouch": (965,1090,36,198), "jump": (1095,1225,15,195),
     "block": (1228,1356,36,198), "cblock": (1358,1484,36,198),
     "windup": (30,152,290,458), "punch": (156,322,290,458), "knee": (362,472,290,458),
     "kick": (482,648,290,458), "kick_high": (650,830,283,458), "sweep": (962,1175,290,458),
     "jkick": (1195,1328,285,458), "jkick2": (1335,1536,285,458),
     "cast_a": (8,116,575,723), "cast_b": (116,226,575,723), "cast": (226,362,575,723),
     "coil": (525,632,578,723), "rise": (636,760,575,723), "uppercut": (755,945,575,723),
     "fall": (912,1012,600,723), "dash_a": (1032,1142,578,723), "dash_b": (1142,1272,578,723),
     "dash_hit": (1262,1422,578,723)}),
   ("art/sprites/capoeira_002.png", magenta, {
     "idle2": (20,300,290,650), "cpunch": (395,730,380,650), "ckick": (800,1140,400,665),
     "jpunch": (1205,1480,235,590), "jpunch2": (1535,1895,210,620)})],
  orbs=[(235,296,768,806), (308,388,768,806)]),
 "indigena": dict(
  base=500, height=43, colours=indigena_colours, stray=None, head=.42,
  sheets=[("art/sprites/indigena.png", glow, {
     "idle": (18,142,44,245), "wf1": (165,286,44,245), "wf2": (288,405,44,245), "wf3": (408,522,44,245),
     "wf4": (532,652,44,245), "wb1": (660,760,44,245), "wb2": (770,878,44,245), "wb3": (874,972,44,245),
     "crouch": (975,1085,100,245), "jump": (1095,1240,15,240), "block": (1242,1362,44,245),
     "cblock": (1376,1502,80,245),
     "windup": (10,132,300,485), "punch": (148,292,300,485), "knee": (294,412,300,485),
     "kick_high": (598,756,298,485), "cpunch": (752,890,335,485), "sweep": (918,1106,345,485),
     "jpunch": (1158,1292,290,485), "jpunch2": (1288,1408,290,485), "jkick": (1395,1532,310,485),
     "cast_a": (12,126,578,740), "cast_b": (128,242,578,740), "cast": (242,340,590,740),
     "coil": (545,642,585,742), "rise": (672,772,578,742), "fall": (885,992,585,742),
     "dash_a": (1028,1137,585,748), "dash_b": (1134,1262,585,748), "dash_hit": (1252,1388,580,748)}),
   ("art/sprites/indigena_002.png", magenta, {
     "idle2": (15,295,270,675), "kick": (335,720,270,675), "ckick": (740,1125,380,675),
     "jkick2": (1165,1545,200,590), "uppercut": (1595,1875,150,590)})],
  orbs=[(112,170,768,806), (200,272,768,806)]),
}

EXTRA = ("hit_air", "down", "getup", "win_a", "win_b")
REACT = {   # x0, x1 of those five on the first sheet, then y0, y1
 "fighter": ([(284, 424), (430, 586), (612, 724), (740, 840), (872, 974)], (818, 966)),
 "capoeira": ([(414, 600), (614, 822), (848, 1028), (1078, 1229), (1286, 1430)], (795, 975)),
 "indigena": ([(362, 509), (557, 765), (793, 940), (988, 1126), (1177, 1319)], (800, 1000)),
 "trucker": ([(543, 717), (768, 946), (1000, 1140), (1232, 1331), (1381, 1491)], (830, 998)),
 "spy": ([(413, 590), (639, 833), (902, 1026), (1168, 1284), (1377, 1499)], (845, 1000)),
}

def biggest(m):
    """The figure in a box, without bits of its neighbours."""
    lab, n = ndimage.label(ndimage.binary_dilation(m > 0, np.ones((5, 3))))
    sizes = ndimage.sum(m > 0, lab, range(1, n + 1))
    m = np.where(lab == 1 + int(np.argmax(sizes)), m, 0)
    ys, xs = np.nonzero(m)
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

def shrink(m, s, accent=1.3, head=0):
    h, w = round(m.shape[0] * s), round(m.shape[1] * s)
    out = np.zeros((h, w), np.uint8)
    for y in range(h):
        for x in range(w):
            cell = m[int(y / s):int((y + 1) / s), int(x / s):int((x + 1) / s)]
            k = np.bincount(cell.ravel(), minlength=7).astype(float)
            if k[1:].sum() < cell.size * .45:
                continue
            k[0] = 0
            k[2] *= 1.1; k[3] *= 1.2; k[6] *= 1.2; k[5] *= 1.1; k[4] *= accent if y < h * head else 1.3
            out[y, x] = k.argmax()
    return out

def headgear_only(s, head, stray):
    """Only the headband or feathers, at most 14 rows, keep the extra layer."""
    ys = np.nonzero(s == 4)[0]
    if len(ys):
        low = (s == 4) & (np.arange(s.shape[0])[:, None] > min(ys.min() + 13, int(s.shape[0] * head)))
        s[low] = stray or 1
    return s

def main(name):
    W = WHO[name]
    figs, scale = {}, None
    for path, mask, boxes in W["sheets"]:
        a = np.array(Image.open(path).convert("RGB")).astype(int)
        cls = W["colours"](a, mask(a))
        got = {n: biggest(cls[y0:y1, x0:x1].copy()) for n, (x0, x1, y0, y1) in boxes.items()}
        if scale is None:
            scale = first = W["height"] / got["idle"].shape[0]
            idle_h = got["idle"].shape[0]
        else:       # every extra image repeats the idle stance, as a size reference
            if "idle" in got:       # newer images: idle, then breathing out
                first = scale * idle_h / got.pop("idle").shape[0]
                got["breathe_b"] = got.pop("idle2")
            else:
                first = scale * idle_h / got["idle2"].shape[0]
                del got["idle2"]
        for n, m in got.items():
            m = np.pad(m, 1)
            if name == "capoeira":
                m = add_shirt(m, W["height"] / first)
            m[ndimage.binary_dilation(m > 0, np.ones((3, 3))) & (m == 0)] = 1     # outline
            s = shrink(m, first)
            if name != "capoeira":
                s = headgear_only(s, W["head"], W["stray"])
            if name == "trucker":
                red = np.nonzero(s == 4)[0]
                top = red.min() if len(red) else 0
                s[(s == 6) & (np.arange(s.shape[0])[:, None] > top + 4)] = 3
            if name == "spy":
                s[s == 6] = 2
            figs[n] = s
    path, mask, _ = W["sheets"][0]
    a = np.array(Image.open(path).convert("RGB")).astype(int)
    cls = W["colours"](a, mask(a))
    boxes, (y0, y1) = REACT[name]
    extra = {}
    for n, (x0, x1) in zip(EXTRA, boxes):
        m = np.pad(biggest(cls[y0:y1, x0:x1].copy()), 1)
        if name == "capoeira" and n.startswith("win"):
            m = add_shirt(m, W["height"] / scale)
        m[ndimage.binary_dilation(m > 0, np.ones((3, 3))) & (m == 0)] = 1
        s = shrink(m, scale)
        if name != "capoeira":
            s = headgear_only(s, W["head"] if n.startswith("win") else 1, W["stray"])
        if name == "spy":
            s[s == 6] = 2
        extra[n] = s
    h = figs["idle"].shape[0]
    for n, rows in (("breathe_a", 1), ("breathe_b", 2)):     # breathing: shorten the legs
        if n in figs:
            continue
        figs[n] = np.delete(figs["idle"], np.linspace(h * .65, h * .9, rows).astype(int), axis=0)

    figs.update(extra)
    ids, anchors = {}, {}
    sheet = Image.new("RGB", (9 * 64, -(-len(figs) // 9) * 60), (90, 140, 190))
    d = ImageDraw.Draw(sheet)
    for i, (n, s) in enumerate(figs.items()):
        num = ids[n] = W["base"] + (90 + EXTRA.index(n) if n in EXTRA else i)
        im = Image.new("RGBA", (s.shape[1], s.shape[0]))
        for (y, x), v in np.ndenumerate(s):
            if v:
                im.putpixel((x, y), RGB[int(v)] + (255,))
        im.save(f"art/poses/{num}.png")
        xs = np.nonzero(s == 4)[1]
        if name in ("trucker", "spy"):      # by the largest dark mass: hair and beard
            lab, count = ndimage.label(ndimage.binary_opening(s == 1, disk(1)))
            if count:
                big = 1 + int(np.argmax(ndimage.sum(lab > 0, lab, range(1, count + 1))))
                xs = np.nonzero(lab == big)[1]
        if name == "capoeira":          # anchored by the hair
            xs = np.nonzero(s[:9] == 1)[1]
        anchors[num] = round(float(xs.mean() if len(xs) else s.shape[1] / 2), 1)
        x, y = i % 9 * 64, i // 9 * 60
        sheet.paste(im, (x + (64 - im.width) // 2, y + 58 - im.height), im)
        d.text((x + 1, y), n, fill=(0, 0, 0))

    a = np.array(Image.open(W["sheets"][-1 if name == "spy" else 0][0]).convert("RGB")).astype(int)
    orbs = []
    for x0, x1, y0, y1 in W["orbs"]:
        r, g, b = channels(a[y0:y1, x0:x1])
        k = np.where(g > 110, 3, 0)                  # 3 edge, 1 body, 2 core
        k[(g > 180) & (r > 120)] = 1
        k[(g > 230) & (r > 220)] = 2
        if name == "capoeira":       # a green ball with a dark rim, in the trouser palette
            k = np.array([0, 3, 2, 1])[k]
        if name == "spy":            # the fan: white and pink with a dark rim
            cls = spy_colours(a[y0:y1, x0:x1], magenta(a[y0:y1, x0:x1]))
            k = np.array([0, 1, 2, 3, 0, 0, 2])[cls]
        if name == "fighter":        # the can, in body colours: rim, label, shine
            box = a[y0:y1, x0:x1]
            k = np.where(magenta(box), 3, 0)          # magenta() is true on the figure
            k[(k > 0) & (box.max(axis=2) < 70)] = 1
            k[(k > 0) & (box.sum(axis=2) > 330)] = 2
        ys, xs = np.nonzero(k)
        part = Image.fromarray(k[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.uint8))
        hh = min(16, max(8, round(16 * part.height / part.width)))
        orb = Image.new("L", (16, 16), 0)
        orb.paste(part.resize((16, hh), Image.NEAREST), (0, (16 - hh) // 2))
        orbs.append(np.array(orb).tolist())
    json.dump({"ids": ids, "anchors": anchors, "orbs": orbs}, open(f"art/poses/{name}.json", "w"))
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(f"art/{name}_poses_preview.png")
    print(len(figs), name, "poses")

if __name__ == "__main__":
    main(sys.argv[1])
