#!/usr/bin/env python3
"""Plays a Vortex Tracker / ProTracker 3 module (ZX Spectrum, AY chip) and writes what the NES
channels should do for it, in the recording format of nsf_capture.py (<name>.regs.gz).
Run by hand when a tune is added, giving its folder under art/music (other/p_pp).

The AY's three voices become the two pulses and the triangle (the lowest one, or whichever
plays an "envelope bass"); its noise goes to the noise channel. The module's ticks, 48.8 a
second as on the Pentagon these were written for, are spread over the NES's 60 Hz frames, the same way in every turn of the loop."""
import gzip
import math
import sys
from pathlib import Path

AY_CLOCK = 1773400
NES_CLOCK = 1789773
TICKS = 48.828                               # a second
C1 = 32.703                                  # the module's note 0
NOISE_CYCLES = [4, 8, 16, 32, 64, 96, 128, 160, 202, 254, 380, 508, 762, 1016, 2034, 4068]


def word(d, at):
    return d[at] | d[at + 1] << 8


def signed(v, bits=16):
    return v - (1 << bits) if v >> (bits - 1) else v


def tone_of(note):
    """The AY period of a note."""
    return round(AY_CLOCK / 16 / (C1 * 2 ** (note / 12)))


class Channel:
    def __init__(self):
        self.addr = 0
        self.wait = self.skip = 1
        self.on = False
        self.note = self.target = 0
        self.volume = 15
        self.sample, self.ornament, self.envelope = 1, 0, False
        self.vib_on = self.vib_off = self.vib_left = 0
        self.slide_delay = self.slide_left = self.slide_step = self.slide_goal = 0
        self.porta = False
        self.restart()

    def restart(self):
        self.sample_at = self.ornament_at = 0
        self.fade = self.noise_slide = self.env_slide = 0
        self.slide = self.accumulated = 0
        self.slide_left = self.vib_left = 0


class Module:
    def __init__(self, data):
        self.d = data
        assert data[:14] in (b"Vortex Tracker", b"ProTracker 3."[:14]) or data[:12] == b"ProTracker 3"
        self.speed, count, self.loop = data[0x64], data[0x65], data[0x66]
        self.patterns = word(data, 0x67)
        self.order = [data[0xC9 + i] // 3 for i in range(count)]
        self.channels = [Channel() for _ in range(3)]
        self.noise_base = self.env_base = self.env_shape = 0
        self.env_delay = self.env_left = self.env_step = self.env_sliding = 0
        self.position = 0
        self.open_pattern()

    def open_pattern(self):
        at = self.patterns + 6 * self.order[self.position]
        for i, c in enumerate(self.channels):
            c.addr = word(self.d, at + 2 * i)

    def byte(self, c):
        c.addr += 1
        return self.d[c.addr - 1]

    def take_word(self, c):
        return self.byte(c) | self.byte(c) << 8

    def set_envelope(self, c, shape):
        self.env_shape = shape
        self.env_base = self.byte(c) << 8 | self.byte(c)      # high byte first
        c.envelope = True
        self.env_sliding = self.env_left = 0

    def read_row(self, c):
        before_note, before_slide = c.note, c.slide
        effects = []
        while True:
            b = self.byte(c)
            if b >= 0xF0:
                c.ornament, c.envelope, c.ornament_at = b - 0xF0, False, 0
                c.sample = self.byte(c) // 2
            elif b >= 0xD1:
                c.sample = b - 0xD0
            elif b == 0xD0:
                break
            elif b >= 0xC1:
                c.volume = b - 0xC0
            elif b == 0xC0:
                c.on = False
                c.restart()
                break
            elif b >= 0xB2:
                self.set_envelope(c, b - 0xB1)
                c.ornament_at = 0
            elif b == 0xB1:
                c.skip = self.byte(c)
            elif b == 0xB0:
                c.envelope, c.ornament_at = False, 0
            elif b >= 0x50:
                c.note, c.on = b - 0x50, True
                c.restart()
                break
            elif b >= 0x40:
                c.ornament, c.ornament_at = b - 0x40, 0
            elif b >= 0x20:
                self.noise_base = b - 0x20
            elif b >= 0x10:
                if b == 0x10:
                    c.envelope = False
                else:
                    self.set_envelope(c, b - 0x10)
                c.sample, c.ornament_at = self.byte(c) // 2, 0
            elif b:
                effects.append(b)
        for effect in reversed(effects):
            if effect == 1:                                   # glide
                c.slide_delay = self.byte(c)
                c.slide_left = c.slide_delay or 1
                c.slide_step = signed(self.take_word(c))
                c.porta, c.vib_left = False, 0
            elif effect == 2:                                 # slide to the new note
                c.slide_delay = self.byte(c)
                c.slide_left = c.slide_delay
                self.take_word(c)
                step = abs(signed(self.take_word(c)))
                c.slide_goal = tone_of(c.note) - tone_of(before_note)
                c.slide = before_slide
                c.slide_step = -step if c.slide_goal - c.slide < 0 else step
                c.target, c.note = c.note, before_note
                c.porta, c.vib_left = True, 0
            elif effect == 3:
                c.sample_at = self.byte(c)
            elif effect == 4:
                c.ornament_at = self.byte(c)
            elif effect == 5:                                 # vibrato: on and off
                c.vib_on, c.vib_off = self.byte(c), self.byte(c)
                c.vib_left, c.slide_left, c.slide = c.vib_on, 0, 0
            elif effect == 8:
                self.env_delay = self.env_left = self.byte(c)
                self.env_step = signed(self.take_word(c))
            elif effect == 9:
                self.speed = self.byte(c)
        c.wait = c.skip

    def row(self):
        """-> True when the song has just gone back to its loop position."""
        looped = False
        for i, c in enumerate(self.channels):
            c.wait -= 1
            if c.wait:
                continue
            if i == 0 and self.d[c.addr] == 0:
                self.position += 1
                if self.position == len(self.order):
                    self.position, looped = self.loop, True
                self.open_pattern()
                self.noise_base = 0
            self.read_row(c)
        return looped

    def tick(self):
        """-> per channel (tone period or None, volume, noise or not, envelope or not), then the
        noise period and the envelope's (period, shape)."""
        add_noise = add_env = 0
        out = []
        for c in self.channels:
            tone, volume, noise, env = None, 0, False, False
            if c.on:
                at = word(self.d, 0x69 + 2 * c.sample)
                loop, length = self.d[at], self.d[at + 1]
                if c.sample_at >= length:
                    c.sample_at = loop
                p = at + 2 + 4 * c.sample_at
                b0, b1 = self.d[p], self.d[p + 1]
                offset = signed(word(self.d, p + 2)) + c.accumulated
                if b1 & 0x40:
                    c.accumulated = offset
                orn = word(self.d, 0xA9 + 2 * c.ornament)
                oloop, olength = self.d[orn], self.d[orn + 1]
                if c.ornament_at >= olength:
                    c.ornament_at = oloop
                note = min(max(c.note + signed(self.d[orn + 2 + c.ornament_at], 8), 0), 95)
                period = (offset + c.slide + tone_of(note)) & 0xFFF
                if c.slide_left:
                    c.slide_left -= 1
                    if not c.slide_left:
                        c.slide += c.slide_step
                        c.slide_left = c.slide_delay
                        if c.porta and ((c.slide_step < 0 and c.slide <= c.slide_goal) or
                                        (c.slide_step >= 0 and c.slide >= c.slide_goal)):
                            c.note, c.slide_left, c.slide = c.target, 0, 0
                level = b1 & 15
                if b0 & 0x80:
                    c.fade = min(c.fade + 1, 15) if b0 & 0x40 else max(c.fade - 1, -15)
                level = min(max(level + c.fade, 0), 15)
                volume = (c.volume * level + 7) // 15
                env = c.envelope and not b0 & 1
                if b1 & 0x80:
                    step = (signed((b0 >> 1) | 0xF0, 8) if b0 & 0x20 else (b0 >> 1) & 0x0F) + c.env_slide
                    if b1 & 0x20:
                        c.env_slide = step
                    add_env += step
                else:
                    add_noise = (b0 >> 1) + c.noise_slide
                    if b1 & 0x20:
                        c.noise_slide = add_noise
                tone = None if b1 & 0x10 else period
                noise = not b1 & 0x80
                c.sample_at += 1
                if c.sample_at >= length:
                    c.sample_at = loop
                c.ornament_at += 1
                if c.ornament_at >= olength:
                    c.ornament_at = oloop
            if c.vib_left:
                c.vib_left -= 1
                if not c.vib_left:
                    c.on = not c.on
                    c.vib_left = c.vib_on if c.on else c.vib_off
            out.append((tone, volume, noise, env))
        noise_period = (self.noise_base + add_noise) & 31
        envelope = (self.env_base + add_env + self.env_sliding) & 0xFFFF
        if self.env_left:
            self.env_left -= 1
            if not self.env_left:
                self.env_left = self.env_delay
                self.env_sliding += self.env_step
        return out, noise_period, (envelope, self.env_shape)


def play(path):
    """-> the ticks of the intro and one turn of the loop, and where the loop starts."""
    m = Module(path.read_bytes())
    ticks, starts, seen, turns = [], None, -1, 0
    while True:
        before = m.position
        looped = m.row()
        if starts is None and m.position == m.loop:
            starts = len(ticks)
        if looped:
            turns += 1
            if turns == 1:                    # the second time through is the loop proper
                first_end = len(ticks)
            else:
                break
        for _ in range(m.speed):
            ticks.append(m.tick())
    return ticks[:first_end], starts, ticks[first_end:]


def voices_of(tick):
    """-> three (frequency or None, AY volume 0..15, is envelope bass), and (noise Hz, volume)."""
    channels, noise_period, (envelope, shape) = tick
    voices, noise = [], (0, 0)
    for tone, volume, has_noise, env in channels:
        freq, bass = None, False
        if env and shape in (8, 10, 12, 14) and envelope:     # a repeating envelope is a tone
            freq = AY_CLOCK / ((512 if shape in (10, 14) else 256) * envelope)
            volume, bass = 13, True
        else:
            if env:
                volume = 11
            if tone:
                freq = AY_CLOCK / 16 / tone
        if has_noise and volume > noise[1]:
            noise = (AY_CLOCK / 16 / max(noise_period, 1), volume)
        voices.append((freq, volume, bass))
    return voices, noise


def level(volume):
    """The AY's volume steps are logarithmic, the NES's linear."""
    return round(13 * 2 ** ((volume - 15) / 2)) if volume else 0


def period(freq, divider):
    return round(NES_CLOCK / (divider * freq)) - 1


def registers(tick, low):
    """One frame of the recording; `low` is the channel that usually plays the bass."""
    voices, noise = voices_of(tick)
    bass = next((i for i, v in enumerate(voices) if v[2] and v[1]), low)
    r = [0x30, 0, 0, 0x30, 0, 0, 0x80, 0, 0, 0x30, 0]
    freq, volume, _ = voices[bass]
    if freq and volume > 4:
        while period(freq, 32) > 2047:
            freq *= 2
        p = max(period(freq, 32), 2)
        r[6:9] = [0xFF, p & 255, p >> 8]
    for slot, i in enumerate(i for i in range(3) if i != bass):
        freq, volume, _ = voices[i]
        if freq and level(volume):
            while period(freq, 16) > 2047:
                freq *= 2
            p = period(freq, 16)
            if p >= 8:
                duty = (0x80, 0x40)[slot]
                r[3 * slot:3 * slot + 3] = [duty | 0x30 | level(volume), p & 255, p >> 8]
    if level(noise[1]):
        rate = min(range(16), key=lambda n: abs(math.log(NES_CLOCK / NOISE_CYCLES[n] / noise[0])))
        r[9:11] = [0x30 | max(level(noise[1]) * 2 // 3, 1), rate]
    return r + [0x0F, 0]


def lowest(ticks):
    """The channel with the lowest middle pitch."""
    middle = []
    for i in range(3):
        heard = sorted(v[0] for t in ticks for v in [voices_of(t)[0][i]] if v[0] and v[1])
        middle.append(heard[len(heard) // 2] if heard else 1e9)
    return middle.index(min(middle))


def frames(ticks):
    return [ticks[min(int(f * TICKS / 60.0988), len(ticks) - 1)] for f in range(round(len(ticks) * 60.0988 / TICKS))]


if __name__ == "__main__":
    for name in sys.argv[1:]:
        base = Path(f"art/music/{name}/{Path(name).name}")
        first, starts, again = play(base.with_suffix(".pt3"))
        low = lowest(first)
        intro = [bytes(registers(t, low)) for t in frames(first[:starts])]   # up to the loop
        loop = [bytes(registers(t, low)) for t in frames(again)]
        data = intro + loop * (24000 // len(loop) + 2)        # long enough to find the loop in
        base.with_suffix(".regs.gz").write_bytes(gzip.compress(b"".join(data), 9, mtime=0))
        print(f"{name}: {len(first) / TICKS:.1f} s, then a loop of {len(again) / TICKS:.1f} s; bass in channel {low}")
