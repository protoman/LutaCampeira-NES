#!/usr/bin/env python3
"""Every text of the options, score, attract and result screens -> build/menu.inc.
Edit the bios and taunts here."""
from pathlib import Path

exec(Path("tools/hudfont.py").read_text().split("chr_data = bytearray()")[0].replace("from boldfont import BOLD", ""))

# in the order of the characters: Taekwon, Rodrigo, Hina, Xangô, Potira, Buddy, Huang, Mané,
# Sleepy-D, Mosca, Puton.  Bios: up to 6 lines of 28.  Taunts: up to 2 lines of 30.
BIOS = [
    ["FROM SEOUL, KOREA.", "HE TRAINED FAR FROM HOME", "AND MISSES THE CITY LIGHTS.", "HIS KICKS ARE FASTER", "THAN HIS TEXT REPLIES."],
    ["FROM THE PAMPAS, BRAZIL.", "A GAUCHO WITH A GUITAR", "AND A WIDE HAT.", "BIBIANA ASKED HIM TO BE", "HOME FOR DINNER."],
    ["FROM JAPAN.", "COSPLAYER BY DAY,", "FIGHTER BY NIGHT.", "SHE NEEDS THE PRIZE MONEY", "FOR HER NEXT COSTUME."],
    ["FROM SALVADOR, BRAZIL.", "CAPOEIRA IS HIS DANCE,", "HIS PRAYER AND HIS FIGHT.", "THE SPIRITS ARE WATCHING."],
    ["FROM THE DEEP FOREST.", "SHE DEFENDS HER VILLAGE", "AGAINST ALL INVADERS,", "FROM THIS WORLD OR NOT."],
    ["FROM THE OPEN ROAD.", "TRUCKER, THREE DAYS AWAKE,", "FUELLED BY BAD COFFEE.", "DO NOT TOUCH HIS CAP."],
    ["FROM CHINA.", "A SPY WITH A FAN", "AND A SHARP MIND.", "SHE IS AFTER ONE CHIP,", "AND IT IS NOT A SNACK."],
    ["FROM THE BIG CITY.", "HE HAS A CAN IN HIS HAND", "AND NO PLAN AT ALL.", "UNDEFEATED AT THE BAR."],
    ["FROM THE GOLDEN HOUSE.", "HE SAYS HE IS THE BEST", "FIGHTER EVER. MANY PEOPLE", "SAY SO. TREMENDOUS PEOPLE."],
    ["FROM MARS, HE HOPES.", "THE RICHEST MAN ALIVE,", "FOR NOW.", "HE BOUGHT THIS TOURNAMENT", "AND RENAMED IT."],
    ["FROM THE KREMLIN.", "HE RIDES BEARS SHIRTLESS", "AND CALLS EVERY DEFEAT", "A SPECIAL OPERATION."],
]
TAUNTS = [
    ["GOOD FIGHT. NOW STRETCH", "BEFORE YOU TRY AGAIN."],
    ["BAH, TCHE! NOT EVEN", "MY HORSE FALLS THAT EASY."],
    ["THAT WOULD LOOK GREAT", "IN SLOW MOTION!"],
    ["THE SPIRITS SAY:", "PRACTICE MORE."],
    ["THE FOREST WARNED YOU."],
    ["KEEP ON TRUCKIN'.", "AWAY FROM ME."],
    ["THANKS FOR THE DANCE.", "I TOOK YOUR WALLET."],
    ["HOLD MY CAN. OH,", "YOU ALREADY LOST."],
    ["NOBODY LOSES LIKE YOU.", "SAD!"],
    ["I COULD BUY YOU.", "I WOULD NOT."],
    ["THIS WAS NEVER A FIGHT.", "IT WAS AN OPERATION."],
]
DEFAULT_TABLE = [("MANE", 5000), ("BUDY", 4000), ("HINA", 3000), ("KWON", 2000), ("HUAN", 1000)]

def t(s):
    return [CHARS.index(c) for c in s]

out = [f"MENU_SPACE = {CHARS.index(' ')}", f"MENU_DASH = {CHARS.index('-')}", f"MENU_POINT = {CHARS.index('>')}"]
def data(label, values):
    values = list(values)
    for i in range(0, len(values), 24):
        out.append((f"{label}:\n" if i == 0 else "") + "  .byte " + ",".join(map(str, values[i:i + 24])))

def screen(label, *lines):
    """lines: (row, column or None to centre, palette, text)"""
    b = []
    for row, col, pal, s in lines:
        b += [row, (32 - len(s)) // 2 if col is None else col, pal] + t(s) + [255]
    data(label, b + [255])

# the long texts live in the loading bank: map it (BANK_LOAD) to read them
out.append('.pushseg\n.segment "LOADDATA"')
# the menu screens: mapped with BANK_LOAD while they are printed
screen("scr_options", (5, None, 1, "OPTIONS"), (9, 6, 0, "DIFFICULTY"), (11, 6, 0, "ROUND TIME"),
       (13, 6, 0, "MUSIC VOLUME"), (15, 6, 0, "VOICES"), (17, 6, 0, "MUSIC TEST"), (19, 6, 0, "SOUND TEST"),
       (21, 6, 0, "SCORES"), (23, 6, 0, "BACK"), (26, None, 0, "A: PLAY OR CHOOSE  B: BACK"))
screen("scr_scores", (5, None, 1, "BEST SCORES"), (24, None, 0, "PRESS A"))
screen("scr_name", (5, None, 1, "NEW HIGH SCORE"), (10, 10, 0, "SCORE"), (13, None, 0, "ENTER YOUR NAME"),
       (21, None, 0, "UP DOWN: LETTER"), (23, None, 0, "A: NEXT  B: BACK"))
screen("scr_modes", (5, None, 1, "GAME MODE"), (10, 12, 0, "ARCADE"), (12, 12, 0, "VERSUS"),
       (14, 12, 0, "BONUS"), (16, 12, 0, "RETURN"))
screen("scr_bonus", (5, None, 1, "BONUS"), (10, 12, 0, "FUSCA"), (12, 12, 0, "TILES"), (14, 12, 0, "SANDBAG"), (16, 12, 0, "RETURN"))
for i, lines in enumerate(BIOS):
    assert len(lines) <= 6 and max(map(len, lines)) <= 28, lines
    screen(f"bio{i}", *[(14 + 2 * k, None, 0, s) for k, s in enumerate(lines)])
for i, lines in enumerate(TAUNTS):
    assert len(lines) <= 2 and max(map(len, lines)) <= 30, lines
    screen(f"taunt{i}", *[(26 + k, None, 3, s) for k, s in enumerate(lines)])
out.append(".popseg")
for name in ("bio", "taunt"):
    out.append(f"{name}_lo: .lobytes " + ",".join(f"{name}{i}" for i in range(11)))
    out.append(f"{name}_hi: .hibytes " + ",".join(f"{name}{i}" for i in range(11)))

data("txt_score", t("SCORE "))
# the words of difficulty (0-2), music volume (3-6) and voices (7-8), six letters each
data("txt_words", [c for w in ("EASY", "NORMAL", "HARD", "HIGH", "MEDIUM", "LOW", "OFF", "ON", "OFF")
                   for c in t(w.ljust(6))])
data("time_tens", [3, 6, 9])
data("time_units", [0, 0, 9])
data("name_chars", t("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 "))
data("default_table", [v for n, s in DEFAULT_TABLE for v in t(n) + [int(c) for c in f"{s:06}"]])
Path("build/menu.inc").write_text("\n".join(out) + "\n")

# the result screen keeps its own copy of the lettering in the last bank of its 128 KB
assert max(b & 63 for b in Path("build/post_ex.bin").read_bytes()) < 31, "no room for the lettering"
