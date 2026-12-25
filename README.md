# LutaCampeira-NES

A one-on-one fighting game for the NES (MMC5 mapper), written in 6502 assembly.

Two fighters (Taekwon and Gaucho), weak and strong attacks, motion and charge
specials, blocking, rounds, result screens, sound effects and two stages.

## Building

Needs `cc65`, `make`, Python 3 with Pillow, NumPy and SciPy, and FCEUX to run.

    make run                 # Korean stage
    make run STAGE=gaucho    # mission ruins stage

The ROM is written to `build/fighter.nes`. Each build holds one stage.

The gaucho stage's music is not included in this repository. Without
`art/music/milonga-para-as-missoes.mid` that stage builds silent.

## Controls

A punches and B kicks: tap for weak, hold for strong. Hold away from the
opponent to block. Moves below are written facing right.

| Fighter | Move                 | Input                          |
|---------|----------------------|--------------------------------|
| Taekwon | projectile           | down, down-forward, forward + A |
| Taekwon | rising uppercut      | forward, down, down-forward + A |
| Taekwon | spinning kick        | down, down-back, back + B       |
| Gaucho  | boleadeiras          | hold back, then forward + A     |
| Gaucho  | spur flip kick       | hold down, then up + B          |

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
