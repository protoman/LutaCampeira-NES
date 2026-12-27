#!/usr/bin/env python3
"""Records what an .nsf tune writes to the sound chip, frame by frame, by playing it in FCEUX.
Run by hand when a tune is added, giving its folder under art/music (other/car_chase); the build reads the recordings (<name>.regs.gz), not the
.nsf files. The recording is 11 registers and a sample-started byte per 60 Hz frame."""
import gzip, os, subprocess, sys, tempfile
from pathlib import Path

LUA = """emu.speedmode('maximum')
local r = {}; for a = 0x4000, 0x4017 do r[a] = 0 end
r[0x4015] = 0x0F
local started = 0
for a = 0x4000, 0x4017 do
  memory.registerwrite(a, function(addr, size, v)
    r[addr] = v or memory.getregister('a')
    if addr == 0x4015 and AND(r[addr], 16) ~= 0 then started = r[0x4012] + 1 end
  end)
end
local out = io.open('%s', 'wb')
for f = 1, %d do
  emu.frameadvance()
  for _, a in ipairs({0x4000,0x4002,0x4003,0x4004,0x4006,0x4007,0x4008,0x400A,0x400B,0x400C,0x400E,0x4015}) do
    out:write(string.char(r[a] %% 256))
  end
  out:write(string.char(started %% 256)); started = 0
end
out:close(); os.exit()
"""

def capture(path, frames):
    with tempfile.TemporaryDirectory() as tmp:
        raw, lua = f"{tmp}/raw", f"{tmp}/c.lua"
        Path(lua).write_text(LUA % (raw, frames))
        env = dict(os.environ, HOME=tmp, QT_QPA_PLATFORM="offscreen", SDL_AUDIODRIVER="dummy")
        subprocess.run(["timeout", "600", "fceux", "--loadlua", lua, path], env=env, capture_output=True)
        return Path(raw).read_bytes()

if __name__ == "__main__":
    for name in sys.argv[1:]:
        path = f"art/music/{name}/{Path(name).name}.nsf"
        data = capture(path, 24000)       # long enough to hear every tune go round twice
        Path(path).with_suffix(".regs.gz").write_bytes(gzip.compress(data, 9, mtime=0))
        print(name, len(data) // 13, "frames")
