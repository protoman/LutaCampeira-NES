#!/usr/bin/env python3
"""The manual's screenshots, taken from build/fighter.nes with Mesen, without a window.

  MESEN=/path/to/Mesen python3 tools/manual_shots.py [name ...]

Writes manual/shots/*.png. Mesen runs with a throwaway HOME, so your settings are untouched."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ROM = ROOT / "build/fighter.nes"
SHOTS = ROOT / "manual/shots"

# The driver: a scene is a Lua coroutine that waits, presses, pokes and takes pictures.
LUA = r'''
local OUT = "%OUT%/"
local addr = {}
for line in io.lines("%LABELS%") do
  local a, n = line:match("^al (%x+) %.([%w_]+)$")
  if a then addr[n] = tonumber(a, 16) end
end
local pads = {{}, {}}
emu.addEventCallback(function()
  for p = 1, 2 do
    local t = {}
    for _, k in ipairs({"a","b","start","select","up","down","left","right"}) do t[k] = pads[p][k] == true end
    emu.setInput(t, 0, p - 1)      -- the port is the third argument
  end
end, emu.eventType.inputPolled)
local function rd(n, i) return emu.read(addr[n] + (i or 0), emu.memType.nesMemory) end
local function wr(n, v, i) emu.write(addr[n] + (i or 0), v, emu.memType.nesMemory) end
local function wait(n) for _ = 1, n do coroutine.yield() end end
local function hold(n, a, b)
  local function set(s) local t = {}; for k in (s or ""):gmatch("%a+") do t[k] = true end; return t end
  pads[1], pads[2] = set(a), set(b); wait(n); pads[1], pads[2] = {}, {}
end
local function press(a, b) hold(6, a, b); wait(6) end
local function shot(name)
  local buf = emu.getScreenBuffer()
  local f = io.open(OUT .. name .. ".raw", "wb")
  for i = 1, 256 * 240 do
    local p = buf[i]; f:write(string.char((p >> 16) & 255, (p >> 8) & 255, p & 255))
  end
  f:close()
end
local function title() wait(400); press("start"); wait(60) end        -- past the warning
local scene = coroutine.create(function()
%SCENE%
end)
emu.addEventCallback(function()
  if coroutine.status(scene) == "dead" then return end     -- stopping takes a frame
  local ok, err = coroutine.resume(scene)
  if not ok then emu.stop(3) end
  if coroutine.status(scene) == "dead" then emu.stop(0) end
end, emu.eventType.endFrame)
'''

VERSUS = '''title(); press("start"); wait(40); press("down"); press("a"); wait(60)
press("a", nil); wait(10); press(nil, "right"); press(nil, "a"); wait(90)
'''
# the selection card of each fighter, in the order of FIGHTERS
CARD = [0, 4, 3, 6, 7, 2, 5, 1, 8, 9, 10]
# the special to show, inputs facing right
QCF = 'hold(4,"down"); hold(4,"down right"); hold(10,"right a")'
CHARGE = 'hold(70,"left"); hold(10,"right a")'
FIGHTERS = ["kwon", "gaucho", "cosplayer", "capoeira", "indigena", "trucker", "spy", "fighter",
            "president", "billionaire", "puton"]
MOVE = [QCF, CHARGE, QCF, QCF, QCF, CHARGE, CHARGE, QCF, CHARGE, CHARGE, CHARGE]

SHOW = {"fighter": 18}            # frames until the move is worth a picture, if not 8

SCENES = {
    "warning": 'wait(300); shot("warning")',
    "menus": '''title(); shot("title")
press("start"); wait(40); shot("modes")
press("down"); press("down"); press("a"); wait(40); shot("bonuslist")''',
    "options": 'title(); press("down"); press("start"); wait(60); shot("options")',
    "select": 'title(); press("start"); wait(40); press("a"); wait(90); shot("select")',
    "continue": '''title(); press("start"); wait(40); press("a"); wait(60); press("a"); wait(500)
for _ = 1, 120 do if rd("mode") == 2 then break end wr("health", 0, 0); wait(10) end
wait(90); shot("result"); press("a"); wait(150); shot("continue")''',
}
for i, name in enumerate(FIGHTERS):
    rival = (i + 1) % 8
    SCENES[name] = VERSUS + f'''wr("cursor", {CARD[i]}, 0); wr("cursor", {CARD[rival]}, 1); wr("arena", {i}); wait(20)
press("a"); wait(50); shot("vs_{name}"); press("a"); wait(260)
shot("stage_{name}")
hold(14, "right"); {MOVE[i]}; wait({SHOW.get(name, 8)}); shot("move_{name}")'''
    if i == 0:
        SCENES[name] += '\nwait(120); press("start"); wait(20); shot("pause")'
for n, bonus in enumerate(("fusca", "tiles", "sandbag")):
    pick = 'press("down"); ' * n
    play = {"fusca": 'hold(30,"right"); press("b"); wait(30); hold(4,"up right"); wait(50)',
            "tiles": 'for _ = 1, 12 do hold(3,"a"); wait(3) end',
            "sandbag": 'hold(34,"right"); wait(30); press("a")'}[bonus]
    SCENES[bonus] = f'''title(); press("start"); wait(40); press("down"); press("down"); press("a"); wait(30)
{pick}press("a"); wait(60); press("a"); wait(120); {play}; shot("bonus_{bonus}")'''


def mesen(exe, home, script):
    return subprocess.run([exe, "--testrunner", str(script), str(ROM)], env={**os.environ, "HOME": str(home)},
                          capture_output=True, timeout=120).returncode


def main(wanted):
    exe = os.environ.get("MESEN") or sys.exit("set MESEN to the Mesen program")
    SHOTS.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        script = tmp / "s.lua"
        # without a settings file Mesen waits for its first-run questions
        config = tmp / ".config/MesenCE"
        config.mkdir(parents=True)
        pad = {"Type": "NesController"}
        (config / "settings.json").write_text(json.dumps({
            "Version": "2.2.1", "ConfigUpgrade": 5,      # or it resets the controllers
            "Debug": {"ScriptWindow": {"AllowIoOsAccess": True, "ScriptTimeout": 30}},
            "Nes": {"Port1": pad, "Port2": pad}}))
        for name in wanted or SCENES:
            script.write_text(LUA.replace("%OUT%", str(tmp)).replace("%LABELS%", str(ROOT / "build/labels.txt"))
                              .replace("%SCENE%", SCENES[name]))
            code = mesen(exe, tmp, script)
            made = list(tmp.glob("*.raw"))
            for raw in made:
                Image.frombytes("RGB", (256, 240), raw.read_bytes()).crop((0, 8, 256, 232)).save(
                    SHOTS / f"{raw.stem}.png")
                raw.unlink()
            print(f"{name}: exit {code}, {len(made)} pictures")


if __name__ == "__main__":
    main(sys.argv[1:])
