#!/usr/bin/env python3
"""The instruction booklet -> manual/LutaCampeira-NES-manual.pdf (A5 landscape).

  python3 tools/manual.py

Needs reportlab, Pillow, NumPy and SciPy, the screenshots of tools/manual_shots.py, and the
DejaVu and Impact fonts. The booklet's texts are below; fighters' stories and taunts come from
tools/menu.py, special moves from art/prompts/special_moves.md, the credits from README.md."""
import ast
import io
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from reportlab.lib.colors import Color, HexColor, black, white
from reportlab.lib.pagesizes import A5, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "manual/LutaCampeira-NES-manual.pdf"
W, H = landscape(A5)

FONTS = Path("/usr/share/fonts/truetype")
for name, path in (("Body", "dejavu/DejaVuSans.ttf"), ("Bold", "dejavu/DejaVuSans-Bold.ttf"),
                   ("Head", "msttcorefonts/Impact.ttf")):
    pdfmetrics.registerFont(TTFont(name, str(FONTS / path)))
pdfmetrics.registerFontFamily("Body", normal="Body", bold="Bold", italic="Body", boldItalic="Bold")

NIGHT, PAPER, INK = HexColor("#10123a"), HexColor("#fbf4e2"), HexColor("#1d1a2b")
GOLD, ORANGE, RED, BLUE = HexColor("#ffc629"), HexColor("#f2760f"), HexColor("#b8211a"), HexColor("#1f4fc4")

# ---------------------------------------------------------------- texts
STORY = [
    "There is a fight with no posters, no tickets and no referee worth the name. Fighters hear "
    "of it in bars, on truck radios, in village squares and in the back rooms of embassies.",
    "This year the richest man alive bought the whole tournament and renamed it. Money from the "
    "golden house is riding on it, and so is a very special operation from the Kremlin.",
    "Eight challengers answer the call, each with their own reasons: a costume to pay for, a "
    "village to defend, a chip to steal, a dinner not to miss.",
    "Beat the other seven, and the three men behind the curtain will have to step out and fight.",
]
# in the game's order: file name of the screenshots, name, home, a tip
FIGHTERS = [
    ("kwon", "TAEKWON", "Seoul, Korea", "Keep them out with the Ki Wave, then meet their jump with a Rising Tiger."),
    ("gaucho", "RODRIGO", "The pampas, Brazil", "Hold back while you wait: the boleadeira is then ready at once."),
    ("cosplayer", "HINA", "Japan", "Throw a Heart Flare and follow it in."),
    ("capoeira", "XANGÔ", "Salvador, Brazil", "His rising attack is a kick: it is on B."),
    ("indigena", "POTIRA", "The deep forest", "Mix arrows with the Tribal Dash so they cannot sit and block."),
    ("trucker", "BUDDY", "The open road", "The Air Horn needs no direction: just keep tapping A up close."),
    ("spy", "HUANG", "China", "Crouch to charge the Grapnel Leap without being an easy target."),
    ("fighter", "MANÉ", "The big city", "Close the distance behind a thrown can."),
    ("president", "SLEEPY-D", "The golden house", "He charges everything. Do not let him sit and wait."),
    ("billionaire", "MOSCA", "Mars, he hopes", "He attacks from above and below. Block, then answer."),
    ("puton", "PUTON", "The Kremlin", "Nothing but charged attacks, and they hurt. Press him."),
]

# ---------------------------------------------------------------- material from the project
menu = ast.parse((ROOT / "tools/menu.py").read_text())
LISTS = {n.targets[0].id: ast.literal_eval(n.value) for n in menu.body
         if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in ("BIOS", "TAUNTS")}
SPECIALS = {}
for line in (ROOT / "art/prompts/special_moves.md").read_text().splitlines():
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    if line.startswith("|") and len(cells) >= 6 and "+" not in cells[1] and ".wav" in cells[5]:
        SPECIALS.setdefault(cells[1].upper(), []).append((cells[2].rstrip("!"), cells[3], cells[4]))


def command(text):
    """The list's input notation, in words a player can follow (facing right)."""
    button = text.split()[-1]
    if text.startswith(">"):
        return f"hold ← , then → + {button}"
    if text.startswith("^"):
        return f"hold ↓ , then ↑ + {button}"
    if text.startswith("tap"):
        return f"tap {button} again and again"
    motion, _, button = text.partition("+")
    return f"{' '.join(motion.strip())} + {button.strip()}"


def title_logo():
    """art/paint/logo.webp without its white background, inside the letters too."""
    a = np.array(Image.open(ROOT / "art/paint/logo.webp").convert("RGB"), int)
    white_here = a.min(axis=2) > 232
    regions, count = ndimage.label(white_here)
    edge = set(regions[0]) | set(regions[-1]) | set(regions[:, 0]) | set(regions[:, -1])
    gone = list(edge - {0})
    for n, box in enumerate(ndimage.find_objects(regions), 1):      # holes: white inside a black line
        y, x = (slice(max(0, s.start - 4), s.stop + 4) for s in box)
        hole = regions[y, x] == n
        ring = ndimage.binary_dilation(hole, iterations=4) & ~ndimage.binary_dilation(hole, iterations=1)
        if n not in gone and hole.sum() > 6 and (a[y, x][ring].max(axis=1) < 140).mean() > .55:
            gone.append(n)
    solid = ~np.isin(regions, gone)
    solid = ndimage.binary_erosion(solid, iterations=1)             # the pale fringe
    alpha = ndimage.uniform_filter(solid.astype(float), 3)          # and a soft edge
    out = Image.fromarray(a.astype(np.uint8)).convert("RGBA")
    out.putalpha(Image.fromarray((alpha * 255).astype(np.uint8)))
    return out.crop(out.getbbox())


def portraits():
    mock = Image.open(ROOT / "art/player_select.png").convert("RGB")
    ImageDraw.Draw(mock).rectangle([68, 130, 183, 197], fill=mock.getpixel((300, 160)))   # "1P"
    villains = Image.open(ROOT / "art/backgrounds/villains.png").convert("RGB")
    sx, sy = (74, 431, 788, 1150), (150, 538)
    card = lambda i, j: mock.crop((sx[i] + 8, sy[j] + 6, sx[i] + 316, sy[j] + 204))
    boss = lambda x: villains.crop((x + 23, 340, x + 23 + 384, 340 + 247))
    face = Image.open(ROOT / "art/portraits/gaucho.png").convert("RGB")
    tall = round(face.width * 198 / 308)
    gaucho = face.crop((0, 0, face.width, tall)) if tall < face.height else face
    return [card(0, 0), gaucho, card(3, 0), card(2, 1), card(3, 1), card(2, 0), card(0, 1),
            card(1, 0), boss(48), boss(563), boss(1057)]


# the author's paintings in art/paint/: a page of their own before the fighter's
# file, and how much of the sideways trim comes off the left (0.5 is even)
FULL = {"gaucho": ("rodrigo.png", 1), "capoeira": ("xango.png", .7), "indigena": ("potira.png", .5), "cosplayer": ("hina.png", .8),
        "trucker": ("buddy.webp", .5), "spy": ("hwang.webp", .5), "fighter": ("mane.webp", .5),
        "president": ("sleepy_donnie.webp", .5), "billionaire": ("mosca.webp", .5),
        "puton": ("puton.webp", .5)}
# or in place of the game portrait: file and the part of it shown
CLOSE = {"cosplayer2": ("hina.png", (60, 0, 780, 480))}

# ---------------------------------------------------------------- drawing
c = canvas.Canvas(str(OUT), pagesize=(W, H))
c.setTitle("LutaCampeira-NES - instruction booklet")
c.setAuthor("Upperland Studios")
page = [0]


def picture(im, x, y, w=None, h=None, frame=None, smooth=False):
    """Bottom left at x,y; give w or h (or both)."""
    if w is None:
        w = h * im.width / im.height
    if h is None:
        h = w * im.height / im.width
    if not smooth and im.width <= 600:          # pixel art: enlarge so viewers do not blur it
        im = im.resize((im.width * 4, im.height * 4), Image.NEAREST)
    buf = io.BytesIO()
    if im.mode == "RGBA" or im.width > 600 and not smooth:
        im.save(buf, "PNG")
    else:
        im.convert("RGB").save(buf, "JPEG", quality=92) if smooth else im.save(buf, "PNG")
    buf.seek(0)
    c.drawImage(ImageReader(buf), x, y, w, h, mask="auto")
    if frame:
        c.setStrokeColor(frame)
        c.setLineWidth(1.6)
        c.rect(x, y, w, h, stroke=1, fill=0)
    return w, h


def full_page(name, left=.5):
    """A painting over the whole page: full height or width, the excess trimmed. One of a very
    different shape is shown whole, over a soft dark copy of itself."""
    art = Image.open(ROOT / "art/paint" / name).convert("RGB")
    k = max(W / art.width, H / art.height)
    if abs(art.width / art.height / (W / H) - 1) > .12:
        back = art.resize((int(art.width * k / 4), int(art.height * k / 4)))
        back = back.filter(ImageFilter.GaussianBlur(5)).point(lambda v: v * 45 // 100)
        picture(back, (W - art.width * k) / 2, (H - art.height * k) / 2, art.width * k, smooth=True)
        k, left = min(W / art.width, H / art.height), .5
    picture(art, (W - art.width * k) * left, (H - art.height * k) / 2, art.width * k, smooth=True)


def shot(name, x, y, w, caption=None):
    w, h = picture(Image.open(ROOT / f"manual/shots/{name}.png"), x, y, w, frame=NIGHT)
    if caption:
        c.setFont("Body", 6.5)
        c.setFillColor(INK)
        c.drawCentredString(x + w / 2, y - 8, caption)
    return h


def text(body, x, top, width, size=8.5, colour=INK, lead=1.38, space=4, font="Body"):
    """Paragraphs downward from top; returns where they end."""
    style = ParagraphStyle("p", fontName=font, fontSize=size, leading=size * lead, textColor=colour)
    for para in [body] if isinstance(body, str) else body:
        p = Paragraph(para, style)
        _, h = p.wrap(width, H)
        p.drawOn(c, x, top - h)
        top -= h + space
    return top


def heading(label, x, y, size=12, colour=RED, width=None):
    c.setFont("Head", size)
    c.setFillColor(colour)
    c.drawString(x, y, label)
    if width:
        c.setStrokeColor(GOLD)
        c.setLineWidth(2)
        c.line(x, y - 3.5, x + width, y - 3.5)


def new_page(title=None, sub=None, colour=NIGHT):
    """A paper page with a slanted title band."""
    page[0] += 1
    c.setFillColor(PAPER)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    if title:
        for shift, fill in ((7, ORANGE), (4, GOLD), (0, colour)):
            p = c.beginPath()
            p.moveTo(0, H), p.lineTo(W, H), p.lineTo(W, H - 40 - shift)
            p.lineTo(0, H - 30 - shift), p.close()
            c.setFillColor(fill)
            c.drawPath(p, stroke=0, fill=1)
        c.setFont("Head", 22)
        c.setFillColor(white)
        c.drawString(22, H - 27, title)
        if sub:
            c.setFont("Body", 8)
            c.setFillColor(GOLD)
            c.drawRightString(W - 20, H - 24, sub)
    if page[0] > 1:
        c.setFont("Head", 9)
        c.setFillColor(NIGHT)
        c.drawRightString(W - 14, 10, str(page[0]))


def arrow_rows(rows, x, top, widths, size=8, head=True, pitch=15):
    """A table: the first row is the header."""
    y = top
    for n, row in enumerate(rows):
        if n == 0 and head:
            c.setFillColor(NIGHT)
            c.rect(x, y - 4, sum(widths), 14, stroke=0, fill=1)
        elif n % 2 == 0:
            c.setFillColor(HexColor("#f1e5c4"))
            c.rect(x, y - 4, sum(widths), pitch, stroke=0, fill=1)
        at = x
        for value, width in zip(row, widths):
            c.setFont("Bold" if n == 0 and head else "Body", size)
            c.setFillColor(white if n == 0 and head else INK)
            c.drawString(at + 4, y, value)
            at += width
        y -= pitch
    return y


def controller(x, y, w):
    """A plain two-button pad, drawn here."""
    s = w / 200
    c.saveState()
    c.translate(x, y)
    c.scale(s, s)
    c.setFillColor(HexColor("#c9c9d2"))
    c.roundRect(0, 0, 200, 86, 8, stroke=0, fill=1)
    c.setFillColor(HexColor("#22222e"))
    c.roundRect(8, 8, 184, 66, 5, stroke=0, fill=1)
    c.setFillColor(HexColor("#55556a"))
    c.rect(22, 33, 40, 14, stroke=0, fill=1)
    c.rect(35, 20, 14, 40, stroke=0, fill=1)
    for bx, label in ((78, "SELECT"), (104, "START")):
        c.setFillColor(HexColor("#9a9aac"))
        c.roundRect(bx, 24, 20, 8, 4, stroke=0, fill=1)
        c.setFillColor(white)
        c.setFont("Bold", 5.5)
        c.drawCentredString(bx + 10, 37, label)
    for bx, label in ((144, "B"), (172, "A")):
        c.setFillColor(RED)
        c.circle(bx, 30, 11, stroke=0, fill=1)
        c.setFillColor(white)
        c.setFont("Head", 11)
        c.drawCentredString(bx, 26, label)
    c.restoreState()


def callout(px, py, tx, ty, label, right=False):
    c.setStrokeColor(ORANGE)
    c.setLineWidth(1)
    c.line(px, py, tx, ty)
    c.setFillColor(ORANGE)
    c.circle(px, py, 2, stroke=0, fill=1)
    c.setFont("Bold", 7.5)
    c.setFillColor(INK)
    (c.drawString if right else c.drawRightString)(tx + (3 if right else -3), ty - 2.5, label)


FACE = portraits()
LOGO = title_logo()

# ---------------------------------------------------------------- 1: cover
page[0] += 1
full_page("game_cover.png")
lw = W * .46
picture(LOGO, (W - lw) / 2 - 18, 8, lw, smooth=True)
c.setFillColor(NIGHT)
c.rect(0, H - 17, W, 17, stroke=0, fill=1)
c.setFont("Head", 10)
c.setFillColor(GOLD)
c.drawString(12, H - 12.5, "INSTRUCTION BOOKLET")
c.setFillColor(white)
c.drawRightString(W - 12, H - 12.5, "FOR THE 8-BIT NES  •  MMC5")
c.showPage()

# ---------------------------------------------------------------- 2: warning and contents
new_page("BEFORE YOU FIGHT")
c.setFillColor(RED)
c.roundRect(22, H - 150, 250, 88, 6, stroke=0, fill=1)
text(["<b>THIS GAME IS A PARODY.</b>", "It contains adult themes.", "Not for minors."],
     36, H - 76, 225, 11, white)
text("The fighters are made up, or are caricatures made for laughs. Nothing they say or do in "
     "this game is a statement of fact about anyone.", 22, H - 164, 250, 8)
text("LutaCampeira-NES is free software. It is not made, licensed or endorsed by Nintendo.",
     22, H - 204, 250, 7.5)
heading("CONTENTS", 312, H - 66, 14, width=250)
contents = [("The story", 3), ("Controls", 4), ("How to fight", 5), ("Game modes", 6),
            ("Options, continues and scores", 7), ("The challengers", 8), ("The final three", 23),
            ("Bonus stages", 29), ("Credits", 30)]
y = H - 88
for label, at in contents:
    c.setFont("Body", 9.5)
    c.setFillColor(INK)
    c.drawString(312, y, label)
    c.drawRightString(562, y, str(at))
    c.setDash(1, 3)
    c.setStrokeColor(ORANGE)
    c.line(316 + c.stringWidth(label, "Body", 9.5), y, 546, y)
    c.setDash()
    y -= 22
c.showPage()

# ---------------------------------------------------------------- 3: story
new_page("THE STORY", "Guerreiros do Mundo")
text(STORY, 22, H - 62, 270, 10, space=9)
shot("title", 312, H - 62 - 250 * 224 / 256, 250)
for i in range(8):
    picture(FACE[i], 22 + i * 68, 26, 64, 64 * .65, frame=NIGHT, smooth=True)
c.showPage()

# ---------------------------------------------------------------- 4: controls
new_page("CONTROLS", "Player 1 and player 2 use the same buttons")
px, py, pw = 150, H - 200, 270
controller(px, py, pw)
s = pw / 200
callout(px + 42 * s, py + 58 * s, px - 14, py + 80 * s, "UP: jump")
callout(px + 24 * s, py + 40 * s, px - 14, py + 46 * s, "LEFT / RIGHT: walk, block")
callout(px + 42 * s, py + 22 * s, px - 14, py + 12 * s, "DOWN: crouch")
callout(px + 114 * s, py + 26 * s, px + 114 * s, py - 16, "START: pause", True)
callout(px + 172 * s, py + 38 * s, px + 212 * s, py + 78 * s, "A: punch", True)
callout(px + 144 * s, py + 22 * s, px + 212 * s, py + 2 * s, "B: kick", True)
arrow_rows([("In a fight", "Press"),
            ("Weak punch or kick", "tap A or B"),
            ("Strong punch or kick", "hold A or B"),
            ("Block", "hold away from your opponent (↓ too, to block low)"),
            ("Throw", "A + B together, up close"),
            ("Throw them behind you", "hold back + A + B"),
            ("Special moves", "see each fighter's page")], 60, H - 236, (150, 325), 8, pitch=14)
c.showPage()

# ---------------------------------------------------------------- 5: how to fight
new_page("HOW TO FIGHT")
y = H - 62
for title, body in (
    ("WIN THE ROUND", "Empty your opponent's health bar, or have more health when the clock runs out. "
     "A match is won on rounds, shown by the marks at the sides of the screen."),
    ("BLOCK", "Holding away stops punches and kicks. A blocked special still takes a little "
     "health, though never your last point. Blocking does not stop a throw."),
    ("DIZZY", "Take a lot of damage within two seconds and you are left dizzy and open. Press "
     "buttons to shake it off."),
    ("CHARGE MOVES", "Where a move says <b>hold</b>, keep the direction down for a moment before "
     "the second one. You can walk backwards or crouch while you charge."),
    ("DIRECTIONS", "Moves are written for a fighter facing right. When you face left, swap ← and →."),
):
    heading(title, 22, y - 10, 11)
    y = text(body, 22, y - 15, 280, 8.5) - 7
shot("stage_kwon", 330, H - 62 - 170, 194.3, "Health bars at the top, the clock between them")
shot("pause", 362, 32, 130, "START pauses the fight")
c.showPage()

# ---------------------------------------------------------------- 6: modes
new_page("GAME MODES", "Press START, then choose GAME MODE")
for i, (name, label) in enumerate((("modes", "Game Mode"), ("select", "Choose your fighter"),
                                   ("vs_kwon", "Before each match"))):
    shot(name, 22 + i * 186, H - 62 - 150, 171.4, label)
y = H - 236
for title, body, x in (
    ("ARCADE", "One player. Beat the other challengers, then the final three. Your fighter has an "
     "ending of their own.", 22),
    ("VERSUS", "Two players, two controllers. Each picks a fighter, then either pad browses the "
     "arenas with ← and →. A takes one, B goes back.", 208),
    ("BONUS", "Practise any of the three bonus stages with the fighter you like.", 394)):
    heading(title, x, y, 12, width=168)
    text(body, x, y - 10, 172, 8.5)
text("Choose with <b>A</b> for a fighter's usual colours, or <b>B</b> for the others. Two identical "
     "fighters never meet. On the VS screen, A or START skips ahead.", 22, H - 320, 540, 8.5)
c.showPage()

# ---------------------------------------------------------------- 7: options and scores
new_page("OPTIONS, CONTINUES, SCORES")
shot("options", 22, H - 62 - 160, 182.8, "The options screen")
shot("result", 214, H - 62 - 160, 182.8, "After a match")
shot("continue", 406, H - 62 - 160, 182.8 * .855, "Press START before the count ends")
arrow_rows([("Option", "What it does"),
            ("Difficulty", "how sharp the computer is"),
            ("Round time", "30, 60 or 99 seconds"),
            ("Music volume, voices", "set them to taste"),
            ("Music and sound tests", "listen to everything"),
            ("Scores", "the best one-player runs")], 22, H - 248, (110, 160), 7.5, pitch=14)
heading("YOUR SCORE", 312, H - 246, 11, width=250)
text("In Arcade you score for the damage you deal, with extra for the health and time left when "
     "you win a round, and for the bonus stages. Make the table and you may sign it with up to "
     "four characters.", 312, H - 256, 255, 8.5)
c.showPage()

# ---------------------------------------------------------------- 8 to 18: the fighters
for i, (key, name, home, tip) in enumerate(FIGHTERS):
    boss = i >= 8
    if key in FULL:
        page[0] += 1
        full_page(*FULL[key])
        c.setFont("Head", 30)
        for dx, dy, fill in ((2, -2, NIGHT), (0, 0, GOLD)):
            c.setFillColor(fill)
            c.drawString(18 + dx, 16 + dy, name)
        c.showPage()
    new_page(name, ("THE FINAL THREE  •  " if boss else "") + home, RED if boss else NIGHT)
    face = FACE[i]
    if key in CLOSE:
        art, part = CLOSE[key]
        face = Image.open(ROOT / "art/paint" / art).convert("RGB").crop(part)
    fw = 190
    fh = fw * face.height / face.width
    picture(face, 22, H - 60 - fh, fw, frame=NIGHT, smooth=True)
    y = H - 60 - fh - 8
    # the story as the game tells it, in running text
    bio = " ".join(LISTS["BIOS"][i])
    bio = ". ".join(part.strip().capitalize() for part in bio.split(". "))
    for word in ("Seoul", "Korea", "Brazil", "Japan", "China", "Mars", "Kremlin", "Salvador", "Bibiana"):
        bio = re.sub(word, word, bio, flags=re.I)
    y = text(bio, 22, y, fw, 9.5) - 6
    taunt = " ".join(LISTS["TAUNTS"][i])
    text(f"“{taunt}”", 22, y, fw, 9, BLUE, font="Bold")
    shot(f"stage_{key}", 228, H - 60 - 144, 164.6, "Home arena")
    shot(f"move_{key}", 402, H - 60 - 144, 164.6, "A special move")
    heading("SPECIAL MOVES", 228, H - 232, 12, width=339)
    rows = [("Move", "Command (facing right)", "What it is")]
    rows += [(move, command(how), what) for move, how, what in SPECIALS[name]]
    y = arrow_rows(rows, 228, H - 254, (108, 112, 119), 8, pitch=19)
    heading("TIP", 228, y - 16, 12, ORANGE)
    text(tip, 258, y - 5, 309, 9.5)
    c.showPage()

# ---------------------------------------------------------------- 19: bonus stages
new_page("BONUS STAGES", "Between matches in Arcade")
for i, (key, title, body) in enumerate((
    ("fusca", "THE OLD BEETLE", "After the third win. Thirty seconds to wreck a parked car. You can "
     "jump on top of it and keep hitting from there."),
    ("tiles", "THE TILE STACK", "After the sixth win. Mash A and B for five seconds to fill the "
     "power bar, then break the stack with a single blow."),
    ("sandbag", "THE SANDBAG", "After the ninth win. Twenty seconds in the gym. A hit as the bag "
     "swings toward you counts for far more than any other: time them."))):
    x = 22 + i * 186
    shot(f"bonus_{key}", x, H - 62 - 150, 171.4)
    heading(title, x, H - 232, 12, width=171)
    text(body, x, H - 243, 171, 8.5)
c.showPage()

# ---------------------------------------------------------------- 20: credits
new_page("CREDITS")
credits = (ROOT / "README.md").read_text().split("## Credits")[1].split("## License")[0]
items = [" ".join(part.split()) for part in re.split(r"\n- ", "\n" + credits.strip())[1:]]
items = [re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", it) for it in items]
items = [re.sub(r" ?\(`[^`]*`\)", "", it).replace(" in art/sfx/", "").replace("; see art/music/Free_NES_Music_Pack/read_me.txt", "").replace("`", "").replace("&", "&amp;") for it in items]
y = text(["<b>LutaCampeira-NES</b> — Guerreiros do Mundo. © 2026 Iuri Fiedoruk, Upperland Studios."],
         22, H - 60, 540, 9)
y = text([f"• {it}" for it in items], 22, y - 2, 540, 7.2, space=2)
text("Free software under version 2 of the GNU General Public License, without any warranty. The "
     "music listed above keeps its own terms. Source: https://github.com/protoman/LutaCampeira-NES",
     22, y - 6, 420, 7.5)
logo = Image.open(ROOT / "art/upperland_logo.png")
picture(logo, W - 150, 26, 128, smooth=True)
c.showPage()

# ---------------------------------------------------------------- notes and back cover
new_page("NOTES", "Your own tricks and records")
c.setStrokeColor(HexColor("#d9caa0"))
c.setLineWidth(.8)
for row in range(14):
    c.line(22, H - 72 - row * 22, W - 22, H - 72 - row * 22)
c.showPage()
page[0] += 1
c.setFillColor(NIGHT)
c.rect(0, 0, W, H, stroke=0, fill=1)
lw = W * .62
picture(LOGO, (W - lw) / 2, H * .36, lw, smooth=True)
c.setFont("Head", 11)
c.setFillColor(GOLD)
c.drawCentredString(W / 2, H * .28, "A PARODY FIGHTING GAME FOR THE 8-BIT NES  •  ADULTS ONLY")
company = Image.open(ROOT / "art/upperland_logo.png")
picture(company, (W - 130) / 2, 30, 130, smooth=True)
c.showPage()
c.save()
print(OUT, page[0], "pages")
