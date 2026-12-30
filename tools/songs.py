"""Stage music other than the MIDI file: register streams for build/music.inc.

Two sources. The tunes in art/music/other/ were recorded from their .nsf files by
nsf_capture.py, or converted from .pt3 modules by pt3_capture.py. The others are FamiTracker modules, converted by ftm_music.py. Both give eleven
registers per frame, stored here as four channels, each cut into blocks; equal blocks are kept
once. A block is records of [ticks * 8 + mask, the registers in the mask] and ends in 0. The
lists of blocks are in PRG banks 13 and 30 as (bank, address); the blocks fill banks 14 to 29."""
import gzip
from pathlib import Path
import ftm_music

PACK = "art/music/Free_NES_Music_Pack/Famitracker Files/{}.ftm"
FOLDERS = ("other", "ending")                    # recordings are in art/music/<folder>/<name>/
# one per stage, in the fighters' order; None = the MIDI file (FALLBACK, used nowhere else, if it
# is missing)
STAGES = ["lone_fighter", None, "nes_19-upbeat", "nes_11-soft_then_loud", "nes_07-simple", "nes_23-chill",
          "intruder_alert", "car_chase", "encounter", "downhill_in_a_dumpster", "nes_02-doom"]
FALLBACK = "nes_07-jazz"
TITLE, SELECT = "p_pp", "snowball_game"          # the start and player selection screens
# the tune of each fighter's ending, by its mood (there are fewer tunes than endings)
ENDINGS = ["after_the_rain",             # Taekwon: home, and someone waiting
           "after_the_rain",             # Rodrigo: the same
           "spring_thing",               # Hina: a happy day
           "through_sewers",             # Xango: "it is not over yet"
           "spring_thing",               # Potira: a feast
           "through_sewers",             # Buddy: a night drive nobody returns from
           "you_cant_stop_the_disco",    # Huang: away with the loot
           "you_cant_stop_the_disco",    # Mane: the city at night
           "you_cant_stop_the_disco",    # Sleepy-D: a bath of money
           "you_cant_stop_the_disco",    # Mosca: the golden house
           "through_sewers"]             # Puton: prison
CHANNELS = ((0, 3), (3, 3), (6, 3), (9, 2))         # first register and count: pulses, triangle, noise
SONG_BANKS = 16                                  # PRG banks 14..29, segments SONG0..SONG15
TABLES = (("SONGTAB", 0x9A), ("SONGTAB2", 0xBC))  # PRG banks 13 and 30: the lists of blocks
BLOCK = 64                                       # frames
QUIET = [0x30, 0, 0, 0x30, 0, 0, 0x80, 0, 0, 0x30, 0]

def tidy(vol1, lo1, hi1, vol2, lo2, hi2, lin, tlo, thi, nvol, nper, enabled, last):
    """The registers as the player writes them; a silent voice keeps its last pitch."""
    out = []
    for n, (vol, lo, hi) in enumerate(((vol1, lo1, hi1), (vol2, lo2, hi2))):
        if vol & 15 and enabled >> n & 1:
            out += [vol | 0x30, lo, hi & 7]
        else:
            out += [0x30] + last[n * 3 + 1:n * 3 + 3]
    if lin & 0x7F and enabled & 4:
        out += [0xFF, tlo, thi & 7]
    else:
        out += [0x80] + last[7:9]
    if nvol & 15 and enabled & 8:
        out += [nvol | 0x30, nper & 0x8F]
    else:
        out += [0x30, last[10]]
    return out

def recorded(path):
    """(ticks, where the loop starts) from a recording."""
    data = gzip.decompress(Path(path).read_bytes())
    raw = [data[i:i + 13] for i in range(0, len(data), 13)]
    ticks, samples, last = [], [], QUIET
    for r in raw:
        last = tidy(*r[:11], r[11], last)
        ticks.append(tuple(last))
        samples.append(r[12])
    start = next(i for i, t in enumerate(ticks) if t != ticks[0] or samples[i])
    ticks, samples = ticks[start:], samples[start:]
    # The sampled drums cannot be played: a short burst of noise stands in where noise is silent.
    used = [s for s in samples if s]
    kick = max(set(used), key=used.count) if used else 0
    ticks = [list(t) for t in ticks]
    for i, s in enumerate(samples):
        if s:
            for k, level in enumerate((9, 7, 4, 2)):
                if i + k < len(ticks) and ticks[i + k][9] == 0x30:
                    ticks[i + k][9:11] = [0x30 | level, 0x0D if s == kick else 0x07]
    # find the loop: where a stretch near the end was heard before (pitches of silent voices aside)
    def heard(t):
        return tuple(v if t[base] not in (0x30, 0x80) or i == 0 else 0
                     for base, n in CHANNELS for i, v in enumerate(t[base:base + n]))
    h = [heard(t) for t in ticks]
    mark, size = len(h) * 2 // 3, 1500
    want = h[mark:mark + size]
    length = next((n for n in range(600, mark) if h[mark - n] == want[0] and h[mark - n:mark - n + size] == want), None)
    assert length, f"{path}: no loop found; record it for longer"
    intro = mark - length
    while intro and h[intro - 1] == h[intro - 1 + length]:
        intro -= 1
    return ticks[:intro + length], intro

def blocks_of(ticks, loop, size):
    """Cut into blocks of `size` ticks, with one of them starting at the loop."""
    cuts = [ticks[i:min(i + size, end)] for a, end in ((0, loop), (loop, len(ticks))) for i in range(a, end, size)]
    return cuts, -(-loop // size)

def pack(block, base, n):
    records, state = [], None
    for t in block:
        now = t[base:base + n]
        if now == state and records[-1][0] < 31:
            records[-1][0] += 1
            continue
        changed = [i for i in range(n) if state is None or now[i] != state[i]]
        records.append([1, sum(1 << i for i in changed), [now[i] for i in changed]])
        state = now
    return tuple(b for ticks, mask, values in records for b in [ticks * 8 | mask] + values) + (0,)

def recording(name):
    return next((p for f in FOLDERS if (p := Path(f"art/music/{f}/{name}/{name}.regs.gz")).exists()), None)

def convert(name):
    """(for each channel its blocks in playing order, how many, the block the loop starts at)"""
    other = recording(name)
    if other:
        ticks, loop = recorded(other)
    else:
        ticks, loop = ftm_music.simulate(PACK.format(name))[0], 0
    cuts, loop_block = blocks_of([list(t) for t in ticks], loop, BLOCK)
    assert len(cuts) < 256, f"{name}: too long"
    channels = [[pack(b, base, n) for b in cuts] for base, n in CHANNELS]
    size = sum(map(len, {d for c in channels for d in c}))
    print(f"{name:24}{len(ticks) / 60.1:5.0f} s {size:6} bytes, loop from {loop / 60.1:.0f} s")
    return channels, len(cuts), loop_block

def build(have_midi):
    """Assembly for all the songs."""
    assert len(set(STAGES + [FALLBACK])) == len(STAGES) + 1, "two stages share a tune"
    names = list(dict.fromkeys([n or FALLBACK for n in STAGES if n or not have_midi] + ENDINGS + [TITLE, SELECT]))
    songs = {n: convert(n) for n in names}
    kept, banks = {}, [[0, []] for _ in range(SONG_BANKS)]     # block -> label; used, lines
    for n in names:
        for channel in songs[n][0]:
            for data in channel:
                if data in kept:
                    continue
                bank = next((i for i, (used, _) in enumerate(banks) if used + len(data) <= 0x4000), None)
                assert bank is not None, "no room for the music"
                kept[data] = label, _ = f"sb{len(kept)}", bank
                banks[bank][0] += len(data)
                banks[bank][1].append(f"{label}: .byte " + ",".join(map(str, data[:24])))
                banks[bank][1] += ["  .byte " + ",".join(map(str, data[j:j + 24])) for j in range(24, len(data), 24)]
    out = []
    for i, (used, lines) in enumerate(banks):
        if used:
            out += [f'.segment "SONG{i}"'] + lines
    print(f"music: {sum(u for u, _ in banks)} bytes in {sum(1 for u, _ in banks if u)} banks")
    label = lambda n, c: f"s_{n.replace('-', '_')}_{c}"
    used, home = [0] * len(TABLES), []      # each song's four lists go whole into one bank
    for n in names:
        size = 3 * 4 * songs[n][1]
        t = next((t for t in range(len(TABLES)) if used[t] + size <= 0x4000), None)
        assert t is not None, "no room for the lists of blocks"
        used[t] += size
        home.append(TABLES[t][1])
        out.append(f'.segment "{TABLES[t][0]}"')
        for c, channel in enumerate(songs[n][0]):
            entries = [f"{0x9C + 2 * kept[d][1]}, <{kept[d][0]}, >{kept[d][0]}" for d in channel]
            out.append(f"{label(n, c)}:")
            out += ["  .byte " + ", ".join(entries[j:j + 8]) for j in range(0, len(entries), 8)]
    out.append('.segment "CODE"')
    out.append(f"NUM_SONGS = {len(names)}")
    out.append("song_table:  .byte " + ",".join(map(str, home)))
    out.append("song_blocks: .byte " + ",".join(str(songs[n][1]) for n in names))
    out.append("song_loop:   .byte " + ",".join(str(songs[n][2]) for n in names))
    out.append("song_order:  .word " + ",".join(label(n, c) for n in names for c in range(4)))
    out.append("; per stage: the song's number, or $FF for the MIDI file's notes")
    out.append("stage_song:  .byte " + ",".join(
        "$FF" if n is None and have_midi else str(names.index(n or FALLBACK)) for n in STAGES)
        + f",{names.index(SELECT)}" * 3)  # and the three bonus stages'
    out.append("ending_song: .byte " + ",".join(str(names.index(n)) for n in ENDINGS))
    out.append(f"TITLE_SONG = {names.index(TITLE)}")
    out.append(f"SELECT_SONG = {names.index(SELECT)}")
    out.append('.segment "MUSIC"')
    return out
