# LutaCampeira-NES

A one-on-one fighting game for the NES (MMC5 mapper), written in 6502 assembly.

Eight fighters, each with a home stage. Weak and strong attacks, motion, charge
and repeated-press specials, blocking, knockdowns, rounds, result screens, sound
effects and a computer opponent that gets harder as you go.

**This game is a parody. It contains adult themes. Not for minors/underage.**

## Building

Needs `cc65`, `make`, Python 3 with Pillow, NumPy and SciPy, and FCEUX to run.

    make run

The ROM is written to `build/fighter.nes` (MMC5, 128 KB PRG and 512 KB CHR).

The gaucho stage's music is not included in this repository. Without
`art/music/milonga-para-as-missoes.mid` that stage plays the Korean song.

## Controls

A punches and B kicks: tap for weak, hold for strong. Hold away from the
opponent to block. In a one-player game the computer controls the opponent; a
second person takes part by choosing their own fighter with controller 2.

Specials, written facing right. `qcf` is down, down-forward, forward; `qcb` is
down, down-back, back; `dp` is forward, down, down-forward; `charge >` is hold
back, then forward; `charge ^` is hold down, then up; `tap` is press repeatedly.

| Fighter   | Projectile     | Rising       | Travelling or close |
|-----------|----------------|--------------|---------------------|
| Taekwon   | qcf + A        | dp + A       | qcb + B             |
| Rodrigo   | charge > + A   | charge ^ + B |                     |
| Hina      | qcf + A        | dp + A       | qcb + B             |
| Xangô     | qcf + A        | dp + B       | qcb + B             |
| Potira    | qcf + A        | dp + A       | qcb + B             |
| Buddy     | charge > + A (tyre roll) | charge ^ + B | tap A     |
| Huang     | charge > + A   | charge ^ + B | tap A               |
| Mané      | qcf + A        | dp + A       | qcb + B             |

## Layout

- `src/` engine
- `data/fighters/` moves, frames and timings
- `tools/` converters from art and music to NES data
- `art/` source images and music

## Credits

- Korean stage music: "nes_07-simple" by Phillip Miller ("redactionary"),
  free to use; see `art/music/Free_NES_Music_Pack/read_me.txt`.

## License

Copyright (C) 2026 Iuri Fiedoruk

This program is free software; you can redistribute it and/or modify it under
the terms of version 2 of the GNU General Public License as published by the
Free Software Foundation. It is distributed without any warranty. See
`LICENSE`. The music pack listed under Credits keeps its own terms.
