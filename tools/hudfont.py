#!/usr/bin/env python3
"""The lettering drawn by the game itself (round messages, timer, continue): one 4 KB tile bank
in the start screen's font, and the messages as tile numbers."""
from pathlib import Path
from boldfont import BOLD

CHARS = " 0123456789ACDEFGHIKLMNOPRSTUVW.!?BJQXYZ,'-:>ÉÔ"
# 16 tiles each, centred on the top line of the fight; the order gives the message numbers
MESSAGES = ["", "ROUND 1", "ROUND 2", "FINAL ROUND", "FINAL ROUND", "FIGHT!", "K.O.", "TIME UP", "DRAW", "PAUSE", "BONUS STAGE", "MASH A AND B", "TIME YOUR HITS"]
TEXTS = {}                  # (the game over screen: tools/gameover.py)

chr_data = bytearray()
for ch in CHARS:
    rows = BOLD[ch] if ch != " " else []
    plane = bytes(int(r, 2) for r in rows).ljust(8, b"\0")
    chr_data += plane + plane          # both planes: colour 3
Path("build/hud_chr.bin").write_bytes(bytes(chr_data).ljust(4096, b"\0"))

def tiles(text):
    return ",".join(str(CHARS.index(c)) for c in text)

out = [f"DIGIT0 = {CHARS.index('0')}", f"MSG_BONUS = {MESSAGES.index('BONUS STAGE')}", f"MSG_MASH = {MESSAGES.index('MASH A AND B')}", f"MSG_TIME_HITS = {MESSAGES.index('TIME YOUR HITS')}", "msg_tiles:"]
out += [f"  .byte {tiles(m.center(16))}    ; {m}" for m in MESSAGES]
for name, text in TEXTS.items():
    out += [f"txt_{name}: .byte {tiles(text)}", f"TXT_{name.upper()} = {len(text)}"]
Path("build/hud.inc").write_text("\n".join(out) + "\n")

# the arenas' names on the Versus stage select, in the order of the characters
ARENAS = ["SEOUL", "THE PAMPAS", "JAPAN", "SALVADOR", "DEEP FOREST", "THE OPEN ROAD",
          "CHINA", "THE BIG CITY", "GOLDEN HOUSE", "MARS", "THE KREMLIN"]
Path("build/arena.inc").write_text("arena_names:\n"
    + "".join(f"  .byte {tiles(('- ' + n + ' -').center(16) if len(n) <= 12 else n.center(16))}    ; {n}\n"
              for n in ARENAS))
