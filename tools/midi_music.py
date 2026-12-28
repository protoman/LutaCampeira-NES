#!/usr/bin/env python3
"""Stage music -> build/music.inc. Gaucho: the MIDI file, converted here (four APU voices).
The other stages: see songs.py.

Channel use is set for this file: accordions (MIDI channels 0 and 1), guitar (2), marimba
(3), no drums. Timing is kept to the nearest video frame."""
import struct, sys
from pathlib import Path

SONG = {"gaucho": "art/music/meu_boi_barroso.mid"}
FPS = 60.0988
VOICES = ("lead", "harmony", "bass", "drums")

def parse(path):
    """Notes as (channel, start tick, end tick, pitch), the tempo changes and ticks per beat."""
    d = Path(path).read_bytes()
    assert d[:4] == b"MThd"
    _, tracks, div = struct.unpack(">HHH", d[8:14])
    pos, notes, tempos = 14, [], []
    for _ in range(tracks):
        length = struct.unpack(">I", d[pos + 4:pos + 8])[0]
        p, pos = pos + 8, pos + 8 + length
        tick, status, on = 0, 0, {}

        def number():
            nonlocal p
            v = 0
            while True:
                c = d[p]; p += 1
                v = v << 7 | c & 127
                if c < 128:
                    return v
        while p < pos:
            tick += number()
            if d[p] & 128:
                status = d[p]; p += 1
            if status == 0xFF:
                kind = d[p]; p += 1
                n = number()
                if kind == 0x51:
                    tempos.append((tick, int.from_bytes(d[p:p + n], "big")))
                p += n
            elif status in (0xF0, 0xF7):
                n = number()
                p += n
            else:
                hi, ch = status >> 4, status & 15
                a = d[p]; p += 1
                b = 0
                if hi not in (0xC, 0xD):
                    b = d[p]; p += 1
                if hi == 9 and b:
                    on.setdefault((ch, a), []).append(tick)
                elif hi in (8, 9) and on.get((ch, a)):
                    notes.append((ch, on[ch, a].pop(0), tick, a))
    return notes, sorted(tempos), div

def to_frames(notes, tempos, div):
    def seconds(tick):
        t, last, tempo = 0.0, 0, 500000
        for at, new in tempos:
            if at >= tick:
                break
            t += (at - last) * tempo / div / 1e6
            last, tempo = at, new
        return t + (tick - last) * tempo / div / 1e6
    start = seconds(min(n[1] for n in notes))
    out = []
    for ch, a, b, pitch in notes:
        s = round((seconds(a) - start) * FPS)
        out.append((ch, s, max(s + 2, round((seconds(b) - start) * FPS)), pitch))
    return out

def line(notes, length, pick=max):
    """One voice: (pitch, onset) per frame, None where silent."""
    held = [[] for _ in range(length)]
    for _, s, e, pitch in notes:
        for f in range(s, min(e, length)):
            held[f].append((pitch, s))
    return [pick(h) if h else None for h in held]

def ranked(notes, length, rank):
    """One voice: the rank-th highest note held, as (pitch, onset) per frame."""
    held = [[] for _ in range(length)]
    for _, s, e, pitch in notes:
        for f in range(s, min(e, length)):
            held[f].append((pitch, s))
    by = [sorted(dict(h).items(), reverse=True) for h in held]
    return [h[rank] if len(h) > rank else None for h in by]

def drum_line(notes, length):
    """1 kick, 2 snare, 3 hat; one hit at a time, the more important one wins."""
    kind = {35: 1, 36: 1, 41: 1, 38: 2, 40: 2, 37: 2, 39: 2, 42: 3, 44: 3, 46: 3, 54: 3, 70: 3}
    hits = sorted((s, kind[p]) for _, s, _, p in notes if p in kind)
    kept = []
    for s, k in hits:
        if kept and s - kept[-1][0] < 4:
            if k < kept[-1][1]:
                kept[-1] = (kept[-1][0], k)
        else:
            kept.append((s, k))
    out = [None] * length
    for i, (s, k) in enumerate(kept):
        end = kept[i + 1][0] if i + 1 < len(kept) else length
        out[s:end] = [(k, s)] * (end - s)
    return out

def events(voice):
    """Runs of one note -> [value, frames]; value 0 is a rest."""
    runs, last = [], object()
    for v in voice:
        if v == last and runs[-1][1] < 255:
            runs[-1][1] += 1
        else:
            runs.append([v[0] if v else 0, 1])
        last = v
    # slips of a frame or two, and short gaps, are folded into the note before
    tidy = []
    for value, n in runs:
        if tidy and (n <= 2 or (value == 0 and n <= 8)) and tidy[-1][1] + n <= 255:
            tidy[-1][1] += n
        else:
            tidy.append([value, n])
    return tidy

def pack(runs):
    """A byte per note; bit 7 set means a new length follows. 0 ends the voice."""
    out, last = [], None
    for value, n in runs:
        code = value + 1                       # 1 = rest
        if n == last:
            out.append(code)
        else:
            out += [code | 0x80, n]
        last = n
    return out + [0]

def periods(divider):
    return [min(2047, round(1789773 / (divider * 440 * 2 ** ((m - 69) / 12))) - 1) for m in range(24, 97)]

def main():
    import songs
    out, stage = [], "gaucho"
    have = Path(SONG[stage]).exists()
    if have:
        notes, tempos, div = parse(SONG[stage])
        notes = to_frames(notes, tempos, div)
        length = max(e for _, _, e, _ in notes)
        ch = {c: [n for n in notes if n[0] == c] for c in range(16)}
        accordion, marimba = ranked(ch[0], length, 0), ranked(ch[3], length, 0)
        third, guitar = ranked(ch[0], length, 1), ranked(ch[2], length, 0)
        lead = [a or m for a, m in zip(accordion, marimba)]      # the marimba fills the pauses
        harmony = [t or (m if a else None) or g for t, m, a, g in zip(third, marimba, accordion, guitar)]
        bass = line(ch[1] + ch[2], length, min)
        voices = [events(lead), events(harmony), events(bass), events(drum_line(ch[9], length))]
        total = 0
        for name, runs in zip(VOICES, voices):
            data = pack(runs)
            total += len(data)
            out.append(f"song_{name}:")
            out += ["  .byte " + ",".join(map(str, data[i:i + 24])) for i in range(0, len(data), 24)]
            print(f"{name:8}{len(runs):5} notes {len(data):6} bytes")
        print(f"song: {length / FPS:.0f} s, {total} bytes")
        for label, divider in (("pulse", 16), ("tri", 32)):
            table = periods(divider)
            out.append(f"{label}_lo: .byte " + ",".join(str(v & 255) for v in table))
            out.append(f"{label}_hi: .byte " + ",".join(str(v >> 8) for v in table))
    out += songs.build(have)
    Path("build/music.inc").write_text(f"HAS_NOTES = {int(have)}\n" + "\n".join(out) + "\n")

main()
