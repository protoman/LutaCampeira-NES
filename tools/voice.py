#!/usr/bin/env python3
"""The voice clips of art/sfx/*.wav as DPCM samples. Needs ffmpeg.

  voice.py             -> build/voice_NN.dmc and build/voice.inc
  voice.py --rom FILE  -> write the samples into the linked ROM

The DMC only reads $C000-$FFFF, where the code is. So every clip gets its own 8 KB bank:
a copy of the last one ($E000-$FFFF) with the sample in the unused space at VOICE_AT.
Mapping one in changes nothing for the code that is running."""
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

from voicelist import CLIPS

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
VOICE_AT = 0xF000                # must be beyond the fixed bank's code
FIRST_PRG = 62                   # the first of the 8 KB voice banks (see mmc5.cfg)
# DPCM rate number, Hz: the fastest there is. A sample can only step up or down by one level at
# a time, so the faster it runs the louder and truer a voice comes out. A clip too long for it
# (about a second) is said faster.
RATE_NUMBER, RATE = 0x0F, 33144
LONGEST = 4081                   # bytes, the hardware's limit
RAMP = 0.004                     # seconds up from level 0 and back down, so it doesn't click
DRIVE = 3.5                      # how hard the soft parts are pushed up; the peaks are rounded off
FILTER = "highpass=f=150,acompressor=threshold=-24dB:ratio=4:attack=3:release=60"
SOFTEN = "lowpass=f=3000"          # the highs are what the steps follow worst
QUIET = 0.08                     # of the loudest part: below this, the clip is silence
LEAD = 0.06                      # seconds of soft sound kept before the voice gets loud


def decode(path, rate, filters):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-af", filters, "-ac", "1",
                          "-ar", str(rate), "-f", "s16le", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, "<i2").astype(float)


def spoken(path):
    """Where the speech starts and ends, in seconds."""
    x = decode(path, 8000, FILTER)
    loud = np.sqrt(np.convolve(x ** 2, np.ones(160) / 160, "same"))
    top = loud.max()
    on = np.where(loud > QUIET * top)[0]
    # the start is where it gets properly loud, plus the soft consonant just before: a voice
    # that begins with a long breath or a click would seem to lag behind its move
    first = next(i for i in range(len(loud)) if loud[i] > .25 * top and loud[i:i + 640].mean() > .2 * top)
    lead = first
    while lead > 0 and first - lead < LEAD * 8000 and loud[lead - 1] > QUIET * top:
        lead -= 1
    return max(lead / 8000 - .005, 0), min(on[-1] / 8000 + .03, len(x) / 8000)


def sample(clip):
    """-> the DMC bytes, the rate number, the length in frames."""
    path = ROOT / f"art/sfx/{clip}.wav"
    start, end = spoken(path)
    seconds = end - start
    number, rate = RATE_NUMBER, RATE
    room = (LONGEST * 8) / rate - 2 * RAMP - .002
    cut = f"{FILTER},atrim={start:.3f}:{end:.3f},asetpts=PTS-STARTPTS,{SOFTEN}"
    hurry = 1.0
    if seconds > room:
        hurry = seconds / room * 1.01
        cut += f",atempo={hurry:.3f}"
        print(f"voice {clip}: hurried x{hurry:.2f} ({seconds:.2f} s)")
    x = decode(path, rate, cut)[:int(room * rate)]
    x = 60 * np.tanh(DRIVE * x / np.abs(x).max()) / np.tanh(DRIVE)
    fade = np.linspace(0, 1, 150)
    x[:150] *= fade
    x[-150:] *= fade[::-1]
    ramp = int(RAMP * rate)
    target = np.concatenate([np.linspace(0, 64, ramp), 64 + x, np.linspace(64, 0, ramp)])

    size = (len(target) // 8 // 16 + 1) * 16 + 1          # the hardware wants 16n+1 bytes
    assert size <= LONGEST, clip
    target = np.concatenate([target, np.zeros(size * 8 - len(target))])
    level, data = 0, bytearray(size)
    for i, want in enumerate(target):
        up = want > level
        if up and level <= 125:
            level += 2
            data[i // 8] |= 1 << (i % 8)
        elif not up and level >= 2:
            level -= 2
    return data, number, math.ceil(size * 8 / rate * 60)


def samples():
    lengths, rates, frames = [], [], []
    for n, clip in enumerate(CLIPS):
        data, number, lasts = sample(clip)
        (BUILD / f"voice_{n:02}.dmc").write_bytes(data)
        lengths.append((len(data) - 1) // 16)
        rates.append(number)
        frames.append(lasts)
        print(f"voice {clip}: {len(data)} bytes, rate {number:#x}, {lasts} frames")
    table = lambda label, values: f"{label}: .byte " + ",".join(map(str, values)) + "\n"
    (BUILD / "voice.inc").write_text(
        f"VOICE_AT = {(VOICE_AT - 0xC000) // 64}\nVOICE_COUNT = {len(CLIPS)}\nVOICE_FIGHT = {CLIPS.index('fight') + 1}\n"
        + "".join(f"VOICE_{n} = {CLIPS.index(c) + 1}\n" for n, c in (("KO", "ko"), ("TIME", "time-up"), ("DRAW", "draw")))
        + "".join(f"VOICE_{n} = {CLIPS.index(c) + 1}\n" for n, c in
                  (("CONTINUE", "continue"), ("LOSE", "you-loose"), ("WIN", "you-win"),
                   ("OVER", "game-over"), ("NAMES", "names/taekwon")))
        + table("voice_len", lengths) + table("voice_rate", rates) + table("voice_frames", frames)
        # the value for $5117: ROM, in 8 KB units
        + table("voice_bank", [0x80 | FIRST_PRG + n for n in range(len(CLIPS))]))


def patch(path):
    rom = bytearray(path.read_bytes())
    last = 16 + rom[4] * 16384 - 8192
    bank = bytes(rom[last:last + 8192])
    at = VOICE_AT - 0xE000
    assert not any(bank[at:0x1FFA]), "the fixed bank's code has reached VOICE_AT"
    assert FIRST_PRG + len(CLIPS) <= rom[4] * 2 - 2, "no room for the voice banks"
    for n in range(len(CLIPS)):
        data = (BUILD / f"voice_{n:02}.dmc").read_bytes()
        offset = 16 + (FIRST_PRG + n) * 8192
        rom[offset:offset + 8192] = bank[:at] + data + bank[at + len(data):]
    path.write_bytes(rom)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--rom"]:
        patch(Path(sys.argv[2]))
    else:
        samples()
