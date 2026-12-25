"""FamiTracker module -> a compact register stream (pulse 2, triangle, noise).

Covers what this song uses: instrument envelopes (volume, arpeggio, pitch, duty), the volume
column and the pitch slide effects 1xx / 2xx. Anything else stops the build."""
import struct

PATH = "art/music/Free_NES_Music_Pack/Famitracker Files/nes_07-simple.ftm"
REGS = 8    # $4004 $4006 $4007 $4008 $400A $400B $400C $400E

def u32(b, p):
    return struct.unpack_from("<I", b, p)[0]

def blocks(path):
    d = open(path, "rb").read()
    p, out = 22, {}
    while p + 24 <= len(d) and d[p:p + 3] != b"END":
        name = d[p:p + 16].rstrip(b"\0").decode("latin1")
        ver, size = struct.unpack_from("<II", d, p + 16)
        out[name] = (ver, d[p + 24:p + 24 + size])
        p += 24 + size
    return out

def load(path):
    b = blocks(path)
    _, h = b["HEADER"]
    p = h.index(0, 1) + 1
    columns = {h[i]: h[i + 1] + 1 for i in range(p, len(h), 2)}
    _, f = b["FRAMES"]
    count, speed, tempo, rows = struct.unpack_from("<IIII", f, 0)
    order = [list(f[16 + i * 5:21 + i * 5]) for i in range(count)]
    assert tempo == 150, "only the default NTSC tempo is handled"

    _, d = b["PATTERNS"]
    p, patterns = 0, {}
    while p < len(d):
        _, ch, index, items = struct.unpack_from("<IIII", d, p)
        p += 16
        for _ in range(items):
            row = u32(d, p)
            note, octave, inst, vol = d[p + 4:p + 8]
            p += 8
            effects = [(d[p + 2 * c], d[p + 2 * c + 1]) for c in range(columns[ch])]
            p += 2 * columns[ch]
            patterns[ch, index, row] = (note, octave, inst, vol, effects)

    _, q = b["SEQUENCES"]
    p, seqs, keys = 4, {}, []
    for _ in range(u32(q, 0)):
        index, kind = struct.unpack_from("<II", q, p)
        length = q[p + 8]
        loop = struct.unpack_from("<i", q, p + 9)[0]
        p += 13
        values = list(q[p:p + length])
        p += length
        if kind in (1, 2):                           # arpeggio and pitch are signed
            values = [v - 256 if v > 127 else v for v in values]
        seqs[index, kind] = (values, loop)
        keys.append((index, kind))
    for key in keys:                                 # release point and arpeggio mode
        if p + 8 <= len(q):
            setting = u32(q, p + 4)
            p += 8
            assert key[1] != 1 or setting == 0, "only absolute arpeggios are handled"

    _, ins = b["INSTRUMENTS"]
    p, instruments = 4, {}
    for _ in range(u32(ins, 0)):
        index, chip, n = u32(ins, p), ins[p + 4], u32(ins, p + 5)
        assert chip == 1 and n == 5
        p += 9
        instruments[index] = {k: ins[p + 2 * k + 1] for k in range(n) if ins[p + 2 * k]}
        p += 2 * n + 96 * 3
        p += 4 + u32(ins, p)
    return order, speed, rows, patterns, seqs, instruments

def period(note):
    return min(2047, max(8, round(1789773 / (16 * 440 * 2 ** ((note + 24 - 69) / 12))) - 1))

def simulate(path=PATH):
    """Register values for every 60 Hz tick, and the number of ticks in one frame."""
    order, speed, rows, patterns, seqs, instruments = load(path)
    voice = [dict(on=False, note=0, inst=None, vol=15, slide=0, period=0, pos={}) for _ in range(5)]
    ticks = []
    for frame in order:
        for row in range(rows):
            for ch, v in enumerate(voice):
                cell = patterns.get((ch, frame[ch], row))
                if not cell:
                    continue
                note, octave, inst, vol, effects = cell
                assert ch not in (0, 4) or not note, "this channel is not played"
                if inst < 64:
                    v["inst"] = inst
                if vol < 16:
                    v["vol"] = vol
                if 1 <= note <= 12:
                    v.update(on=True, note=octave * 12 + note - 1, pos={})
                    v["period"] = period(v["note"])
                elif note:
                    v["on"] = False
                for effect, value in effects:
                    if effect in (16, 17):           # 1xx up, 2xx down
                        v["slide"] = -value if effect == 16 else value
                    else:
                        assert effect == 0, f"effect {effect} is not handled"
            for _ in range(speed):
                state = [0x30, 0, 0, 0x80, 0, 0, 0x30, 0]
                for ch in (1, 2, 3):
                    v = voice[ch]
                    if not v["on"]:
                        continue
                    step = {}
                    for kind, index in instruments.get(v["inst"], {}).items():
                        values, loop = seqs.get((index, kind), ([], -1))
                        i = v["pos"].get(kind, 0)
                        if i >= len(values):
                            if 0 <= loop < len(values):
                                i = loop
                            elif kind in (0, 4) and values:
                                i = len(values) - 1  # volume and duty hold their last value
                            else:
                                continue             # arpeggio and pitch just end
                        step[kind] = values[i]
                        v["pos"][kind] = i + 1
                    level = step.get(0, 15) * v["vol"] // 15 or int(step.get(0, 15) > 0 and v["vol"] > 0)
                    duty = step.get(4, 0)
                    v["period"] = min(2047, max(8, v["period"] + v["slide"] + step.get(2, 0)))
                    pitch = v["period"]
                    if 1 in step:
                        pitch = min(2047, max(8, period(v["note"] + step[1]) + v["period"] - period(v["note"])))
                    if ch == 1:
                        state[0:3] = [(duty & 3) << 6 | 0x30 | level, pitch & 255, pitch >> 8]
                    elif ch == 2:
                        state[3:6] = [0xFF if level else 0x80, pitch & 255, pitch >> 8]
                    else:
                        note = v["note"] + step.get(1, 0)
                        state[6:8] = [0x30 | level, (note & 15) ^ 15 | (duty & 1) << 7]
                ticks.append(state)
    return ticks, rows * speed

def convert():
    """Assembly lines. Each pattern frame is a block of [ticks, mask, values] records ending in 0;
    identical frames are stored once."""
    ticks, size = simulate()
    frames, order = [], []
    for start in range(0, len(ticks), size):
        records, state = [], None
        for t in ticks[start:start + size]:
            if t == state and records[-1][0] < 255:
                records[-1][0] += 1
                continue
            changed = [i for i in range(REGS) if state is None or t[i] != state[i]]
            records.append([1, sum(1 << i for i in changed)] + [t[i] for i in changed])
            state = t
        data = [b for r in records for b in r] + [0]
        if data not in frames:
            frames.append(data)
        order.append(frames.index(data))
    out = []
    for n, data in enumerate(frames):
        out.append(f"song_frame{n}:")
        out += ["  .byte " + ",".join(map(str, data[i:i + 24])) for i in range(0, len(data), 24)]
    out.append(f"SONG_LENGTH = {len(order)}")
    out.append("order_lo: .byte " + ",".join(f"<song_frame{i}" for i in order))
    out.append("order_hi: .byte " + ",".join(f">song_frame{i}" for i in order))
    print(f"song: {len(ticks) / 60.1:.0f} s, {sum(map(len, frames))} bytes, {len(frames)} distinct frames")
    return out
